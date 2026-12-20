"""t39 - Test 57b (USER 2026-12-17 06:16, Iddy's single-player campaign crash): K2ReportCenter's report table (3 text ids per job,
jobs 0-55 + row 0x38) is indexed by the troop's job; the new jobs (56-71) read past it -> a bad text pointer -> crash in sprintf.
eq.c rc_jobA (0x4721A4, K2ReportCenter::vfunction6) / rc_jobB (0x4724BC, K2ReportCenter 0x472480) map a new job to its base job."""
import struct, subprocess, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
B = 0x2E000000; mu.mem_map(B, 0x100000); EBP = B + 0x80000
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return va + 5 + struct.unpack('<i', rd(va + 1, 4))[0] if rd(va, 1) == b'\xe9' else None
check('0x4721A4 -> rc_jobA (+1 nop), 0x4724BC -> rc_jobB (+4 nops)', (jmp_to(0x4721A4), rd(0x4721A9, 1), jmp_to(0x4724BC), rd(0x4724C1, 4)),
      (NM['rc_jobA'], b'\x90', NM['rc_jobB'], b'\x90' * 4))
def A(job):
    w32(EBP - 0x238, 0xDEAD); mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x800)
    mu.reg_write(UC_X86_REG_EAX, job & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ECX, 0x1111); mu.reg_write(UC_X86_REG_EDX, 0x2222)
    mu.emu_start(NM['rc_jobA'], 0x4721AA, count=10000)
    return (r32(EBP - 0x238), mu.reg_read(UC_X86_REG_ECX), mu.reg_read(UC_X86_REG_EDX), mu.reg_read(UC_X86_REG_ESP) == EBP - 0x800)
def Bf(job):
    w32(EBP - 0x20c, 0x5150); mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x800)
    mu.reg_write(UC_X86_REG_EAX, job & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_EDX, 0x2222)
    mu.emu_start(NM['rc_jobB'], 0x4724C5, count=10000)
    return (mu.reg_read(UC_X86_REG_EAX), mu.reg_read(UC_X86_REG_ECX), mu.reg_read(UC_X86_REG_EDX), mu.reg_read(UC_X86_REG_ESP) == EBP - 0x800)
jobs = [0, 12, 55, 0x38, 56, 57, 60, 61, 64, 65, 67, 68, 69, 70, 71, 72, 73, 200, -1]
base = {56: 4, 57: 5, 60: 27, 61: 38, 64: 39, 65: 1, 67: 5, 68: 0, 69: 20, 70: 2, 71: 5, 72: 13, 73: 13}   # Dwarven Cannoneers 73 -> Mortar 13   # Dwarf Battle Tank 72 -> Mortar 13
want = [base.get(j, j if 0 <= j <= 0x38 else 0) for j in jobs]
check('rc_jobA: original jobs / hero row kept, new jobs -> base job (Javelineers 68 -> 0, High Knights 71 -> 5), past the table -> 0; ecx / edx / stack kept',
      [A(j) for j in jobs], [(w, 0x1111, 0x2222, True) for w in want])
check('rc_jobB: (job) x 6, ecx = [ebp-0x20c], edx / stack kept', [Bf(j) for j in jobs], [(w * 6, 0x5150, 0x2222, True) for w in want])
print('report center: %d checks, %d problems' % (n, bad))
