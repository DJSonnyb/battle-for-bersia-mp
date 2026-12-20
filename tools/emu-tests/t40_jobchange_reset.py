"""t40 - Test 58 (USER 2026-12-17 09:36: a job change kept the old troop's equipment - its weapon model even replaced the new job's
default): eq.c jc_job at 0x702FD9 (K2MenuTrpInfoAndBrck job change, right after the new job is written to entry +0x48) ->
jc_reset: in the MULTIPLAYER Barracks (0xAE1BF1 set) items 0-2 = the new job's WorldMap_TroopInfo row (slot 0, slot 1, armour
min) at variant 0 / the type's first look / level 1, items 3-5 back to variant 0 / first look of their own type, look 0; in the
campaign (flag clear) nothing changes.
Test 58b (USER 17:21: the reset did not happen - 0xAE1BF1 is only set once a network battle starts): a custom army = the flag, OR
the game in the custom set-up states 0x3E / 0x3F (GameApp [0xA75180] +0x7C), OR the menu's troop vector (+0x4C0) one of the
profile's three custom armies ([0xA75ED0] +0x1DC + slot * 0x3C + 0x30); jc_job passes the menu [ebp-0x150].
Test 58g (USER 21:50: "it needs to remove currently equipped equipment so they have nothing equpped"): every item EMPTIED (type -1,
the game's empty item) and look 0 - on a hero's own troop (+0x4c == 0) items 0-2 (the hero's weapons) kept; njeq_ok accepts an
empty item (njeq_fix no longer refills it)."""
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
B = 0x2E000000; mu.mem_map(B, 0x100000)
rd = lambda va, k: bytes(mu.mem_read(va, k))
s16 = lambda a: struct.unpack('<h', rd(a, 2))[0]
def jmp_to(va): return va + 5 + struct.unpack('<i', rd(va + 1, 4))[0] if rd(va, 1) == b'\xe9' else None
check('0x702FD9 -> jc_job (+1 nop)', (jmp_to(0x702FD9), rd(0x702FDE, 1)), (NM['jc_job'], b'\x90'))
# WorldMap_TroopInfo table: [0xA75198 + 0x5C0] -> {rows}; row = 6 ints (slot0, slot1, extra1, extra2, armour min, armour max)
TB, ROWS, ML = B + 0x1000, B + 0x2000, B + 0x8000
w32(0xA75198 + 0x5C0, TB); w32(TB, ROWS)
def row(job, r): mu.mem_write(ROWS + 0x18 * job, struct.pack('<6i', *r))
row(5, (5, -1, -1, -1, 16, 16)); row(57, (5, -1, -1, -1, 49, 49)); row(56, (44, 12, -1, -1, 50, 50)); row(4, (2, 12, -1, -1, 18, 18))
# fake world mesh list: type t -> (n, pairs) with the first look's mesh = 100 + t
w32(NM['eq_fw'], NM['eq_world']); w32(NM['eq_world'] + 0x1F8, ML); w32(ML, 0x63); w32(ML + 4, ML + 0x100)
for t_ in range(0x63):
    w32(ML + 0x100 + t_ * 8, 1); w32(ML + 0x100 + t_ * 8 + 4, ML + 0x1000 + t_ * 16); mu.mem_write(ML + 0x1000 + t_ * 16, struct.pack('<2i', 0, 100 + t_))
w32(NM['eq_bld'] + 0x24, 0)                       # no item names in the test (ITEM_NAME skipped)
T = B + 0x20000
HERO = [False]
def troop():
    mu.mem_write(T, bytes(0x500)); w32(T + 0x4c, 0 if HERO[0] else 1)
    for k, (ty, v, m) in enumerate(((5, 3, 197), (12, 0x4E30, 360), (16, 0x4C05, -1), (-1, 0, -1), (20, 2, 77), (0, 0, -1))):
        it = T + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0)
        mu.mem_write(it + 4, struct.pack('<ihhhh', ty, 3, 2, v & 0xFFFF if v < 0x8000 else v, m))
    w32(T + 0x38, 7); w32(T + 0x48, 5)
def items():
    out = []
    for k in range(6):
        it = T + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0)
        out.append((struct.unpack('<i', rd(it + 4, 4))[0], s16(it + 8), s16(it + 0x0A), s16(it + 0x0C), s16(it + 0x0E)))
    return out, r32(T + 0x38), r32(T + 0x48)
APP, PROF, MENU = B + 0x40000, B + 0x50000, B + 0x60000
w32(0xA75180, APP); w32(0xA75ED0, PROF)
def change(job, mp):
    """mp: False (campaign), True / 'flag' (0xAE1BF1), 'state' (GameApp in 0x3F), 'vec' (menu's vector = custom army slot 2)"""
    troop(); mu.mem_write(0xAE1BF1, bytes([1 if mp in (True, 'flag') else 0]))
    w32(APP + 0x7C, 0x3F if mp == 'state' else 0x1B)
    w32(MENU + 0x4C0, PROF + 0x1DC + 2 * 0x3C + 0x30 if mp == 'vec' else B + 0x70000)
    EBP = B + 0x80000; w32(EBP + 8, job); w32(EBP - 0x150, MENU)
    mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x400); mu.reg_write(UC_X86_REG_EDX, T)
    for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ECX): mu.reg_write(r_, 0x1234)
    mu.emu_start(NM['jc_job'], 0x702FDF, count=200000)
    regs = [mu.reg_read(r_) for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ECX)] + [mu.reg_read(UC_X86_REG_EDX) == T, mu.reg_read(UC_X86_REG_ESP) == EBP - 0x400]
    return items(), regs
troop(); before = items()
got, regs = change(57, False)
check('campaign (flag clear): the job is written, every item and the look kept', (got[0], got[1], got[2]), (before[0], 7, 57))
got, regs = change(57, True)
check('58g: MP Barracks, Knight -> Elf Warrior: all 6 items emptied (type -1, level 1, grade 0, variant 0, look -1), look 0',
      got, ([(-1, 1, 0, 0, -1)] * 6, 0, 57))
check('jc_job keeps ebx / esi / edi / ecx / edx / stack', regs, [0x1234] * 4 + [True, True])
got, regs = change(56, True)
check('58g: MP Barracks -> Dwarf: emptied too', got[0], [(-1, 1, 0, 0, -1)] * 6)
HERO[0] = True; troop(); hb = items()
got, regs = change(56, True)
check('58g: a hero\'s own troop: items 0-2 (the hero\'s weapons) kept, the soldiers\' 3-5 emptied, look 0',
      (got[0][:3], got[0][3:], got[1]), (hb[0][:3], [(-1, 1, 0, 0, -1)] * 3, 0))
HERO[0] = False
got0, _ = change(57, True)
for how in ('state', 'vec'):
    got, regs = change(57, how)
    check('58b: custom army recognised by %s (no network flag) -> the same reset; registers kept' % how, (got, regs), (got0, [0x1234] * 4 + [True, True]))
got, regs = change(57, False)
check('58b: campaign (state 0x1B, its own army vector, no flag) still untouched', (got[0], got[1], got[2]), (before[0], 7, 57))
print('job change reset: %d checks, %d problems' % (n, bad))
