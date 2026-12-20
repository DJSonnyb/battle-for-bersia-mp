"""t44 - solo-Invasion ally AI (net/ally.c; separate test exe 2026-12-17, in every build since Test 59).
ally_tick (net/ally.c, from skill_fix): in an Invasion played alone (MP battle flag 0xAE1BFE, not online, want_mode 1, game state
0x17), every 30th update: each troop of the OTHER human slots (player objects K2LocalPlayer 0x98E37C / K2RemotePlayer 0x996B00),
alive, not a scout, with no AI (+0x51 0), gets behaviour 9 (0x570E50 -> 0x54E930 copy into +0x54 -> 0x55EDD0(1) = +0x51 1).
The local player's troops, AI players' troops (waves), dead troops and troops that already have an AI are left alone; online or
outside Invasion nothing happens; with no behaviour 9 / 1 / 2 in the AI file nothing happens."""
import struct, subprocess, os, sys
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
if 'ally_tick' not in NM:
    print('FAIL t44: ally_tick missing from net.elf (in every build since Test 59)'); sys.exit(1)
B = 0x2E000000; mu.mem_map(B, 0x200000)
rd = lambda va, k: bytes(mu.mem_read(va, k))
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_EIP, ra)
BM, APP = B + 0x1000, B + 0x2000
PL = [B + 0x10000 + k * 0x1000 for k in range(4)]                 # players 0-3
TR = {}                                                              # player -> troop addresses
BODY = {9: B + 0x30000, 1: B + 0x31000}
for i_, b_ in BODY.items(): mu.mem_write(b_, bytes([0x40 + i_]) * 0x1304)
ME = [0]; BODIES = dict(BODY); LOGS = []
def hook(uc, a, size, u):
    if a == 0x466B10: ret(len(PL), 0)
    elif a == 0x466AD0: ret(PL[arg(0)], 4)
    elif a == 0x4A0500: ret(ME[0], 0)
    elif a == 0x4DE970: ret(len(TR.get(mu.reg_read(UC_X86_REG_ECX), [])), 0)
    elif a == 0x4DE990: ret(TR[mu.reg_read(UC_X86_REG_ECX)][arg(0)], 4)
    elif a == 0x4237D0: ret(rd(mu.reg_read(UC_X86_REG_ECX) + 0x4F0, 1)[0], 0)   # test flag: dead
    elif a == 0x570E50: ret(BODIES.get(arg(0), 0), 0)
    elif a == 0x4321A0:
        f = rd(r32(sp() + 8), 9)
        if f.startswith(b'ally AI'): LOGS.append(f)
        ret(0, 0)
CF = B + 0x190000; mu.mem_write(CF, b'\xb8\x00\x01\x00\x00\xc2\x1c\x00'); w32(0x988134, CF)   # CreateFileA -> handle (the log is written)
WF = B + 0x190010; mu.mem_write(WF, b'\xb8\x01\x00\x00\x00\xc2\x14\x00'); w32(0x988140, WF)   # WriteFile -> ok
GT = B + 0x190020; mu.mem_write(GT, b'\xb8\x10\x00\x00\x00\xc3'); w32(0x9881A4, GT)               # GetTickCount
def bad_mem(uc, access, addr, size, value, u): print('unmapped', hex(addr), 'at', hex(uc.reg_read(UC_X86_REG_EIP))); return False
mu.hook_add(UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED, bad_mem)
for x in (0x466B10, 0x466AD0, 0x4A0500, 0x4DE970, 0x4DE990, 0x4237D0, 0x570E50, 0x4321A0): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
def troop(addr, ai=0, dead=0, scout=0):
    mu.mem_write(addr, bytes(0x1400)); w32(addr, 0x9914E8 if scout else 0x995000)
    mu.mem_write(addr + 0x51, bytes([ai])); mu.mem_write(addr + 0x4F0, bytes([dead])); return addr
def setup():
    w32(PL[0], 0x98E37C); w32(PL[1], 0x98E37C); w32(PL[2], 0x996B2C); w32(PL[3], 0x996B00)   # me, ally (local type), waves, ally (remote type)
    TR.clear()
    TR[PL[0]] = [troop(B + 0x40000)]
    TR[PL[1]] = [troop(B + 0x42000), troop(B + 0x44000, dead=1), troop(B + 0x46000, ai=1), troop(B + 0x48000, scout=1)]
    TR[PL[2]] = [troop(B + 0x4A000)]
    TR[PL[3]] = [troop(B + 0x4C000)]
def state(): return {k: [(rd(t + 0x51, 1)[0], rd(t + 0x54, 1)[0]) for t in TR[PL[k]]] for k in range(4)}
def tick(times=30, online=0, mode=1, bfe=1, st=0x17):
    w32(NM['ls_on'], online); w32(NM['want_mode'], mode); mu.mem_write(0xAE1BFE, bytes([bfe]))
    w32(0xA75180, APP); w32(APP + 0x7C, st); w32(0xA62334, BM)
    for _ in range(times):
        mu.reg_write(UC_X86_REG_ESP, B + 0x1F0000); w32(B + 0x1F0000, 0x12345678)
        mu.emu_start(NM['ally_tick'], 0x12345678, count=2000000)
setup(); w32(NM['aa_fr'], 0); tick()
check('solo Invasion: ally slots 1 (K2LocalPlayer) and 3 (K2RemotePlayer) - live troops without AI get behaviour 9 (+0x51 1, body copied); '
      'my troops, the waves (K2AIPlayer), a dead troop, one with its own AI and a scout untouched',
      state(), {0: [(0, 0)], 1: [(1, 0x49), (0, 0), (1, 0), (0, 0)], 2: [(0, 0)], 3: [(1, 0x49)]})
check('logged once per ally slot', len(LOGS), 2)
setup(); tick(29); check('nothing before the 30th update', state()[1][0], (0, 0))
setup(); w32(NM['aa_fr'], 0); tick(online=1); check('online (ls_on): nothing', state()[1][0], (0, 0))
setup(); w32(NM['aa_fr'], 0); tick(mode=0); check('Versus: nothing', state()[1][0], (0, 0))
setup(); w32(NM['aa_fr'], 0); tick(bfe=0); check('not a multiplayer-menu battle: nothing', state()[1][0], (0, 0))
setup(); w32(NM['aa_fr'], 0); tick(st=0x3E); check('not in battle (state 0x3E): nothing', state()[1][0], (0, 0))
setup(); w32(NM['aa_fr'], 0); ME[0] = 1; tick(); s_ = state(); ME[0] = 0
check('local player in slot 1: slot 0 is the ally, slot 1 untouched', (s_[0], s_[1][0]), ([(1, 0x49)], (0, 0)))
setup(); w32(NM['aa_fr'], 0); BODIES.pop(9); tick(); BODIES[9] = BODY[9]
check('no behaviour 9 in the AI file -> behaviour 1', state()[1][0], (1, 0x41))
setup(); w32(NM['aa_fr'], 0); BODIES.clear(); LOGS.clear(); tick(60); BODIES.update(BODY)
check('no behaviour 9 / 1 / 2 -> nothing, logged once', (state()[1][0], len(LOGS)), ((0, 0), 1))
print('ally AI: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
