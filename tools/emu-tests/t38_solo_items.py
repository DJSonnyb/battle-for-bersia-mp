"""t38 - Test 57 (USER 2026-12-16 21:57, weapon models in solo / offline games): the game's own army fill for the local player on
a Live map (SyncSnapshotRosterViaTempBufferA 0x6B2680, solo Invasion / Versus / Missions) now puts the army record's items into the
battle placement (net.c sp_wpnA / sp_wpnB -> wpn_copy), as armyfix and the network path ls_army already did.
  - the two exe sites (after its two 0x6B45A0 calls) jump to the stubs;
  - each stub copies the record's item slots (3 at +0x5c, 3 at +0x1a0; 12 bytes: type, level, mesh) into the EMPTY placement slots,
    leaves a filled one alone, clears the placement's +0x27 flag as the replaced code did, and returns to the right place."""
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
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def ret_now(uc, a, s, u):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_ESP, sp() + 4); mu.reg_write(UC_X86_REG_EIP, ra)
mu.hook_add(UC_HOOK_CODE, ret_now, begin=NM['ls_log'], end=NM['ls_log'])
LOGS = []   # Test 58c: ls_log is inlined - read its sprintf (0x4321A0) calls: fmt + 4 values
def spf(uc, a, s_, u):
    st = sp(); fmt = rd(r32(st + 8), 12)
    if fmt.startswith(b'solo army'): LOGS.append(tuple(struct.unpack('<i', rd(st + 12 + 4 * i, 4))[0] for i in range(4)))
    mu.reg_write(UC_X86_REG_EAX, 0); ret_now(uc, a, s_, u)
mu.hook_add(UC_HOOK_CODE, spf, begin=0x4321A0, end=0x4321A0)
CF = B + 0x90000; mu.mem_write(CF, b'\xb8\x00\x01\x00\x00\xc2\x1c\x00'); w32(0x988134, CF)   # CreateFileA -> handle 0x100 (Test 58c: the log is written)
WF = B + 0x90010; mu.mem_write(WF, b'\xb8\x01\x00\x00\x00\xc2\x14\x00'); w32(0x988140, WF)   # WriteFile -> ok
GT = B + 0x90020; mu.mem_write(GT, b'\xb8\x10\x00\x00\x00\xc3'); w32(0x9881A4, GT)   # GetTickCount   # CreateFileA -> INVALID_HANDLE (wpn_copy's inlined log)
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return va + 5 + struct.unpack('<i', rd(va + 1, 4))[0] if rd(va, 1) == b'\xe9' else None
check('0x6B27F3 (hero placement) -> sp_wpnA, 5 nops after', (jmp_to(0x6B27F3), rd(0x6B27F8, 5)), (NM['sp_wpnA'], b'\x90' * 5))
check('0x6B2855 (other placements) -> sp_wpnB, 5 nops after', (jmp_to(0x6B2855), rd(0x6B285A, 5)), (NM['sp_wpnB'], b'\x90' * 5))
R, P, EBP = B + 0x1000, B + 0x3000, B + 0x80000
OFF = [0x5c, 0x68, 0x74, 0x1a0, 0x1ac, 0x1b8]
def slot(base, k): return struct.unpack_from('<hhi4s', rd(base + OFF[k], 12))[:3]
def run(stub, pslot, back):
    mu.mem_write(R, bytes(0x600)); mu.mem_write(P, b'\xff' * 0x600)
    for k in range(6): mu.mem_write(P + OFF[k], struct.pack('<hhi', -1, 0, -1) + b'\0' * 4)
    mu.mem_write(P + 0x27, b'\x01')
    # record: sword item type 44 level 3 mesh 324 (Rupert's War Hammer copy), shield 12 / 2 / 130, armour (slot 3) 50 / 1 / 5
    mu.mem_write(R + 0x5c, struct.pack('<hhi', 44, 3, 324)); mu.mem_write(R + 0x68, struct.pack('<hhi', 12, 2, 130))
    mu.mem_write(R + 0x1a0, struct.pack('<hhi', 50, 1, 5))
    mu.mem_write(P + 0x68, struct.pack('<hhi', 7, 1, 99))           # a slot the placement already has: kept
    mu.mem_write(R + 0x1c4, struct.pack('<h', 56)); mu.mem_write(R + 0x196, struct.pack('<h', 4))   # Test 58c: Dwarves, Slayer look
    mu.mem_write(P + 0x1c4, struct.pack('<h', 56)); mu.mem_write(P + 0x196, struct.pack('<h', 4))
    w32(EBP - 0x530, R); w32(EBP + pslot, P)
    mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x800)
    for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI): mu.reg_write(r_, 0x1234)
    mu.emu_start(stub, back, count=200000)
    return ([slot(P, k) for k in range(6)], rd(P + 0x27, 1)[0], mu.reg_read(UC_X86_REG_EIP), mu.reg_read(UC_X86_REG_ESP) == EBP - 0x800,
            [mu.reg_read(r_) for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI)])
want = ([(44, 3, 324), (7, 1, 99), (-1, 0, -1), (50, 1, 5), (-1, 0, -1), (-1, 0, -1)], 0, None, True, [0x1234] * 3)
for nm, stub, ps, back in (('sp_wpnA', NM['sp_wpnA'], -0x52c, 0x6B27FD), ('sp_wpnB', NM['sp_wpnB'], -0x534, 0x6B285F)):
    LOGS.clear(); got = run(stub, ps, back); w_ = list(want); w_[2] = back
    check('%s: Test 58c log line "solo army: troop job / look -> battle troop job / look"' % nm, LOGS[-1:], [(56, 4, 56, 4)])
    check('%s: record items into the empty placement slots (kept a filled one), +0x27 cleared, back at %X, stack / registers kept' % (nm, back), got, tuple(w_))
# Test 58d/58f: the solo army troop takes the look of the same troop (id +0x20 = record +0x5A, same job) in the custom army whose
# troops match the deployed records (profile+0x1CC: begin, end; 0x224-byte records) - not the first match over all armies
PR = B + 0x40000; TV = B + 0x48000; TV0 = B + 0x48100; DL = B + 0x58000
T1 = B + 0x50000; T2 = B + 0x51000; T0 = B + 0x52000
mu.mem_write(PR, bytes(0x400)); w32(0xA75ED0, PR); w32(0xAE1D7C, 0)                      # army screen slot 0 (army 1)
def troop(T, rid, job, look):
    mu.mem_write(T, bytes(0x100)); w32(T + 0x20, rid); w32(T + 0x48, job); w32(T + 0x38, look)
troop(T0, 9, 56, 0)                                                                      # army 1: a Dwarf troop, same id, plain look
w32(PR + 0x1DC + 0 * 0x3C + 0x30, TV0); w32(PR + 0x1DC + 0 * 0x3C + 0x34, TV0 + 4); w32(TV0, T0)
troop(T1, 7, 6, 3); troop(T2, 9, 56, 4)                                                  # army 2: Paladins (Dragon Helm), Slayer Dwarves
w32(PR + 0x1DC + 1 * 0x3C + 0x30, TV); w32(PR + 0x1DC + 1 * 0x3C + 0x34, TV + 8); w32(TV, T1); w32(TV + 4, T2)
mu.mem_write(DL, bytes(0x224 * 2))                                                       # deployed records: army 2's two troops
mu.mem_write(DL + 0x5A, bytes([7])); mu.mem_write(DL + 0x1c4, struct.pack('<h', 6))
mu.mem_write(DL + 0x224 + 0x5A, bytes([9])); mu.mem_write(DL + 0x224 + 0x1c4, struct.pack('<h', 56))
w32(PR + 0x1CC, DL); w32(PR + 0x1D0, DL + 0x224 * 2)
def run_fn(fn, args):
    st = EBP - 0x900
    for a_ in reversed(args): st -= 4; w32(st, a_)
    st -= 4; w32(st, 0x6B27FD); mu.reg_write(UC_X86_REG_ESP, st); mu.emu_start(fn, 0x6B27FD, count=400000)
def solo(job, rid, look=0, new_battle=True):
    mu.mem_write(R, bytes(0x600)); mu.mem_write(P, bytes(0x600))
    mu.mem_write(R + 0x1c4, struct.pack('<h', job)); mu.mem_write(P + 0x1c4, struct.pack('<h', job))
    mu.mem_write(R + 0x5A, bytes([rid])); mu.mem_write(R + 0x196, struct.pack('<h', look)); mu.mem_write(P + 0x196, struct.pack('<h', look))
    if new_battle: run_fn(NM['sp_newbattle'], ())
    LOGS.clear(); run_fn(NM['sp_log'], (R, P))
    return struct.unpack('<h', rd(P + 0x196, 2))[0], struct.unpack('<h', rd(R + 0x196, 2))[0], [l for l in LOGS if l[0] == 56 and l[2] == 56]
check('Test 58f: Slayer Dwarves (record look 0) -> look 4 from army 2 (2 of 2 troops match) - not army 1\'s Dwarf troop with the same id',
      solo(56, 9), (4, 4, [(56, 0, 56, 4)]))
check('Test 58f: chosen army kept for the battle; Dragon Helm Paladins keep 3; an unknown id / another job keep their own look',
      [solo(6, 7, 3, False)[:2], solo(56, 8, 2, False)[:2], solo(57, 9, 1, False)[:2]], [(3, 3), (2, 2), (1, 1)])
w32(PR + 0x1D0, DL + 0x224); w32(TV + 4, T1)                                              # army 2 without its Dwarves: ...
mu.mem_write(DL + 0x5A, bytes([9])); mu.mem_write(DL + 0x1c4, struct.pack('<h', 56))      # ... only army 1 matches
check('Test 58f: only army 1 matches -> army 1\'s look (0) used', solo(56, 9)[:2], (0, 0))
w32(0xA75ED0, 0); check('Test 58d: no profile -> look untouched', solo(56, 9)[:2], (0, 0))
w32(NM['sp_logn'], 24); LOGS.clear(); run(NM['sp_wpnA'], -0x52c, 0x6B27FD)
check('sp_log: at most 24 lines a battle', [l for l in LOGS if l == (56, 4, 56, 4)], [])
print('solo army items: %d checks, %d problems' % (n, bad))
