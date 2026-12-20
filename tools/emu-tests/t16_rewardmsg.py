"""t16 - TEST48 reward troop message. Runs the built exe's real Act_TroopChangePlayer::Execute (0x5407C0, whose SetOwner call
0x5407FA now goes to net rw_own), then net rw_tick and the game's real HUD text setter 0x452B70 -> 0x808AA0 -> tx_get -> rw_copy.
Checks: SetOwner still gets every hand-over with the right player (game unchanged); a computer -> human hand-over in network
Invasion with the reward on queues "Reward earned: ..." for the receiving PC and "Player N earned a reward: ..." for the others;
nothing is queued with the reward off, for human -> human or computer -> computer; the line waits while the HUD line is busy and
messages come one at a time.
TEST 61e: reward troops reverted (KR_REWARD 0) - the checks now confirm nothing is queued or shown and SetOwner is unchanged."""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
mu.mem_map(0, 0x1000)
B = 0x2FC00000; mu.mem_map(B, 0x40000)
ACT, T, BM, HUD, G = B, B + 0x1000, B + 0x4000, B + 0x8000, B + 0x10000
P = [B + 0x5000 + 0x100 * i for i in range(6)]
mu.mem_write(HUD, bytes(0x2000))
w32(0xA62334, BM)
for k in range(6): w32(NM['inv_st'] + 4 * k, 0xFFFFFFFF)
st = {'owner_calls': [], 'job': 9}
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, n=200):
    b = bytes(mu.mem_read(a, n)); return b.split(b'\0')[0].decode('latin1')
def fmt(f, ap):
    out = ''; i = 0
    while i < len(f):
        if f[i] == '%' and i + 1 < len(f):
            c = f[i + 1]; v = r32(ap); ap += 4
            out += cstr(v) if c == 's' else str(v - (1 << 32) if v >= 0x80000000 else v); i += 2
        else: out += f[i]; i += 1
    return out
def hook(uc, a, size, u):
    if a == 0x53B130: ret(T, 4)                                   # troop by id
    elif a == 0x466B10: ret(5, 0)                                 # players in the battle
    elif a == 0x466AD0: ret(P[r32(sp() + 4)] if r32(sp() + 4) < 6 else 0, 4)
    elif a == 0x55D880:                                           # K2Troop::SetOwner (thiscall, 1 arg)
        pl = r32(sp() + 4); st['owner_calls'].append(pl); w32(mu.reg_read(UC_X86_REG_ECX) + 0xC, pl); ret(0, 4)
    elif a == 0x431F00: ret(st['job'], 0)
    elif a == 0x4321A0:                                           # sprintf
        d, f = r32(sp() + 4), r32(sp() + 8); s = fmt(cstr(f), sp() + 12).encode() + b'\0'; mu.mem_write(d, s); ret(len(s) - 1, 0)
    elif a == NM['ls_log']: ret(0, 0)
    elif a == 0x426310: ret(G, 0)
    elif a == 0x54E800: ret(HUD, 0)
mu.hook_add(UC_HOOK_CODE, hook)
# ls_log is inlined into rw_note: CreateFileA [0x988134] / WriteFile [0x988140] / GetTickCount [0x9881A4] imports -> stubs; the log text is captured
STUB = B + 0x30000; mu.mem_write(STUB, b'\xf4' * 16); w32(0x988134, STUB); w32(0x988140, STUB + 4); w32(0x9881A4, STUB + 8)
st['log'] = []
def stubs(uc, a, size, u):
    if a == STUB: ret(0x77, 28)                                                       # CreateFileA -> a handle
    elif a == STUB + 4: st['log'].append(bytes(mu.mem_read(r32(sp() + 8), r32(sp() + 12))).decode('latin1').strip()); ret(1, 20)
    elif a == STUB + 8: ret(1234, 0)
mu.hook_add(UC_HOOK_CODE, stubs, begin=STUB, end=STUB + 12)
def run(fn, args=(), ecx=0):
    s = STK + 0x80000
    for x in reversed(args): s -= 4; w32(s, x & 0xFFFFFFFF)
    s -= 4; w32(s, RET); mu.reg_write(UC_X86_REG_ESP, s); mu.reg_write(UC_X86_REG_ECX, ecx); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=2000000)
def setnet(np=3, me=1, spec=0, rw=1):
    w32(NM['ls_on'], 1); w32(NM['want_mode'], 1); w32(NM['want_dmg'], 0 if rw else 1)
    w32(NM['net_nplayers'], np); w32(NM['net_local_slot'], me); w32(NM['net_spec'], spec)
def handover(frm, to, job=9):
    st['job'] = job; w32(T + 0xC, P[frm]); mu.mem_write(ACT, bytes(0x20)); w32(ACT + 0xC, 61); w32(ACT + 0x10, to)
    n0 = len(st['owner_calls']); run(0x5407C0, (), ACT)
    return st['owner_calls'][n0:] == [P[to]] and r32(T + 0xC) == P[to]
def queued():   # Test 61e: with KR_REWARD 0 the compiler drops the queue entirely - no queue, nothing queued
    return [cstr(NM['rw_q'] + 80 * k) for k in range(r32(NM['rw_n']))] if 'rw_n' in NM else []
def tick():   # Test 61e: rw_tick is dropped by the compiler with KR_REWARD 0 (nothing to show)
    if 'rw_tick' in NM: run(NM['rw_tick'])
def hud(): return r32(HUD + 0x994), r32(HUD + 0x998), cstr(HUD + 0x791)
bad = n = 0
def check(name, got, want):
    global bad, n
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
w32(HUD + 0x994, 0xFFFFFFFF)
# TEST 61e (USER 2026-12-19 08:03): reward troops and their message reverted (KR_REWARD 0). Every hand-over must still reach
# SetOwner unchanged, and nothing may be queued or shown - in default network Invasion, a variant, or as a spectator.
setnet()
check('slot 3 -> slot 2 (another player): SetOwner unchanged', handover(3, 2), True)
check('slot 4 -> slot 1 (this PC), Black Wyvern: SetOwner', handover(4, 1, 32), True)
check('slot 0 -> slot 2 (human to human): SetOwner', handover(0, 2), True)
check('slot 3 -> slot 4 (computer to computer): SetOwner', handover(3, 4), True)
setnet(rw=0)
check('a variant: SetOwner', handover(3, 1), True)
setnet(np=3, me=3, spec=1)
check('spectator: SetOwner', handover(3, 0, 1), True)
check('reverted: no reward line queued', queued(), [])
check('reverted: no reward netlog line', [l for l in st['log'] if 'reward' in l], [])
setnet()
tick(); check('reverted: HUD line untouched', hud()[0], 0xFFFFFFFF)
# condition 61 stays false (the PC game's own answer) even after a credit order arrives
D = B + 0x20000; mu.mem_write(D, bytes([1, 3])); run(NM['kr_apply'], (D,))
SELF = B + 0x20100; mu.mem_write(SELF, bytes(0x10)); w32(SELF + 8, 1); w32(SELF + 0xC, 3)
mu.reg_write(UC_X86_REG_EAX, 0x55); run(NM['c61_check'], (), SELF)
check('reverted: condition 61 says no', mu.reg_read(UC_X86_REG_EAX), 0)
print('reward messages: %d checks, %d problems' % (n, bad))
