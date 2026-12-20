"""Test 40: Urukubarr recorders (net/ogre.c) in the built exe, emulated.
K2PlayerOgre vtable slot 0x148 (OnSpecialActionEnd) now points at og_msg: for message kind 13 (the momentum flag) every
combination of value and vector must leave the unit exactly as the original function does, return the same, keep the
registers the caller needs and clean the stack the same (ret 0xC); with ls_on set, one ring record per call with the right
flag before / after and the caller's address."""
import struct, subprocess, itertools
from unicorn import *
from unicorn.x86_const import *
import pefile
EXE = '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe'
SYM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', '/home/claude/battle-for-bersia-mp/net/net.elf'], capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
pe = pefile.PE(EXE); img = pe.get_memory_mapped_image()
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0x400000, (len(img) + 0xFFFF) & ~0xFFFF); mu.mem_write(0x400000, img)
mu.mem_map(0x100000, 0x100000); D = 0x20000000; mu.mem_map(D, 0x100000); END = 0x2FFF0000; mu.mem_map(END, 0x1000)
r32 = lambda a: struct.unpack('<I', mu.mem_read(a, 4))[0]; w32 = lambda a, v: mu.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
slot = r32(0x98FD68)
print('vtable slot 0x148 ->', hex(slot), '= og_msg' if slot == SYM['og_msg'] else 'NOT og_msg')
def call(fn, u, args):
    sp = 0x180000
    for a in reversed(args): sp -= 4; w32(sp, a)
    sp -= 4; w32(sp, END); mu.reg_write(UC_X86_REG_ESP, sp); mu.reg_write(UC_X86_REG_ECX, u)
    for r, v in ((UC_X86_REG_EBX, 0x1111), (UC_X86_REG_ESI, 0x2222), (UC_X86_REG_EDI, 0x3333), (UC_X86_REG_EBP, 0x4444)): mu.reg_write(r, v)
    mu.emu_start(fn, END, count=200000)
    regs = tuple(mu.reg_read(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP))
    return mu.reg_read(UC_X86_REG_EAX), mu.reg_read(UC_X86_REG_ESP) - sp, regs
U = D + 0x1000
def setup(flag, vec):
    mu.mem_write(U, b'\0' * 0x200); w32(U, 0x98FC20); w32(U + 0x30, 0)       # no troop: who = -1
    mu.mem_write(U + 0x198, struct.pack('<ff', *vec)); mu.mem_write(U + 0x1a0, bytes([flag]))
# allocate the ring the way og_reset does (operator new -> a bump in our data page)
def new_hook(uc, a, s, ud):
    sp = uc.reg_read(UC_X86_REG_ESP); ret = r32(sp); uc.reg_write(UC_X86_REG_EAX, D + 0x40000); uc.reg_write(UC_X86_REG_ESP, sp + 4); uc.reg_write(UC_X86_REG_EIP, ret)
mu.hook_add(UC_HOOK_CODE, new_hook, begin=0x8D5E88, end=0x8D5E88)
w32(0x180000 - 4, END); mu.reg_write(UC_X86_REG_ESP, 0x180000 - 4); mu.emu_start(SYM['og_reset'], END, count=10000)
ok = True; n = 0
for ls in (0, 1):
    w32(SYM['ls_on'], ls); w32(SYM['og_i'], 0)
    for flag, vec, val in itertools.product((0, 1), ((0.0, 0.0), (2.5, -1.0), (0.0, -0.0), (0.0, 3.0)), (0, 1, -1, 5)):
        setup(flag, vec); want = call(0x4F3A90, U, (13, val, 0)); st_w = bytes(mu.mem_read(U, 0x200))
        setup(flag, vec); got = call(slot, U, (13, val, 0)); st_g = bytes(mu.mem_read(U, 0x200))
        ok &= want[0] == got[0] and want[1] == got[1] == 0x10 and got[2] == (0x1111, 0x2222, 0x3333, 0x4444) and st_w == st_g; n += 1
    recs = r32(SYM['og_i'])
    if ls == 0: ok &= recs == 0
    else:
        ok &= recs == 32
        ring = r32(SYM['og_buf'])
        rec = bytes(mu.mem_read(ring + 31 * 40, 40))    # last call: flag 1, vec (0,3), value 5
        turn, who, k, op, fb, fa = struct.unpack_from('<ihhBBB', rec, 0)
        ok &= op == 0x40 | 13 and fb == 1 and fa == 1 and struct.unpack_from('<I', rec, 36)[0] == END
print('message 13 through og_msg = original (32 cases x ls_on 0/1; state, result, registers, ret 0xC); records only online:', ok, n)
