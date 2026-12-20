"""t15 - TEST48: troop ids in order packets are 16-bit (map 67: troops past 255 got other troops' orders / a NULL target -> crash).
Runs the built exe's real order writer SerializeAndDispatchBattleCmd 0x7557E0 for every order type that carries troop ids, catches
the packet it sends, then feeds the packet to the real reader CGameCommandManager::DispatchCommand 0x756A70 and records which
troop ids the reader looks up (MissionScript_LookupUnitById 0x597270) and what it hands to DispatchTroopMoveOrTargetCommand
0x4DEC10 (order 0x15). Ids tried: 0, 5, 200, 255, 300, 379, 1000 and "none" (-1). (The same-turn merge 0x758030 is
unreachable in our build - see the end of this file.)"""
import struct, sys
from emu import *
from unicorn import *
from unicorn.x86_const import *
mu.mem_map(0, 0x1000)                                        # fs:[0] (SEH chain) - fs base 0 in the emulator
STB = 0x2FE00000; mu.mem_map(STB, 0x20000)
CM, MGR, VT, FT, FVT, DATA = STB, STB + 0x100, STB + 0x200, STB + 0x1000, STB + 0x2000, STB + 0x8000
STOP = STB + 0x3000; mu.mem_write(STOP, b'\xf4')
w32(CM + 4, 2); w32(CM + 8, MGR); w32(MGR, VT)               # command manager: player 2, sender object with vtable
for k in range(16): w32(VT + 4 * k, STOP)                    # every vtable slot: stop
mu.mem_write(FT, bytes(0x2000)); w32(FT, FVT)                # fake troop: every virtual call stops
for k in range(128): w32(FVT + 4 * k, STOP)
cap = {}
class Stop(Exception): pass
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def hook(uc, a, size, u):
    if a == STOP:
        if cap.get('mode') == 'enc':                              # sender vt[1](player, buf, size): [esp] is the return address
            buf, n = r32(sp() + 8), r32(sp() + 12); cap['pkt'] = bytes(mu.mem_read(buf, n))
        uc.emu_stop()
    elif a == 0x6A3F90: ret(0, 0)                                 # DispatchGlobalStateAction: not single player
    elif a == 0x4235F0: ret(r32(mu.reg_read(UC_X86_REG_ECX) + 0x10), 0)   # troop id of our fake unit objects (+0x10)
    elif a == 0x597270:                                           # LookupUnitById(id)
        v = r32(sp() + 4); cap.setdefault('ids', []).append(v - (1 << 32) if v >= 0x80000000 else v); ret(FT, 4)
    elif a in (0x597220, 0x5972C0, 0x4D2890): ret(FT, 4)         # entry / object / mission target lookups
    elif a == 0x756CEF:                                           # order 7: the troop id the reader stores
        v = mu.reg_read(UC_X86_REG_EDX); cap['t7'] = v - (1 << 32) if v >= 0x80000000 else v
    elif a == 0x759B90: ret(1, 0)                                 # merge: StdVector12::Size - one queued order
    elif a == 0x758F40: ret(QE, 4)                                # merge: operator[] -> our queued order
    elif a == 0x75830F:                                           # merge decided: [ebp-0x2019] = 1 -> merged
        cap['merged'] = mu.mem_read(mu.reg_read(UC_X86_REG_EBP) - 0x2019, 1)[0]; uc.emu_stop()
    elif a == 0x4DEC10:                                           # DispatchTroopMoveOrTargetCommand(pos*, troop, target)
        t, g = r32(sp() + 8), r32(sp() + 12)
        cap['move'] = (t, g - (1 << 32) if g >= 0x80000000 else g); uc.emu_stop()
mu.hook_add(UC_HOOK_CODE, hook)
mu.mem_write(0xA62334, struct.pack('<I', STB + 0x5000))
def run(fn, args, ecx):
    s = STK + 0x80000
    for a in reversed(args): s -= 4; w32(s, a & 0xFFFFFFFF)
    s -= 4; w32(s, RET); mu.reg_write(UC_X86_REG_ESP, s); mu.reg_write(UC_X86_REG_ECX, ecx); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=3000000)
def unit(i, tid):                                             # fake unit object for order 7 (id at +0x10)
    a = DATA + 0x400 + 0x40 * i; mu.mem_write(a, bytes(0x40)); w32(a + 0x10, tid & 0xFFFF); return a
def enc(typ, p2=0, p3=0, p4=0, p5=0, p6=0):
    cap.clear(); cap['mode'] = 'enc'; run(0x7557E0, [typ, p2, p3, p4, p5, p6], CM); return cap.get('pkt')
def dec(pkt):
    cap.clear(); cap['mode'] = 'dec'
    mu.mem_write(DATA, pkt); mu.mem_write(STB + 0x4000, bytes(0x2000))   # reader object: +0x10 = 0 (no replay recording)
    run(0x756A70, [2, DATA, len(pkt)], STB + 0x4000); return cap.get('ids', []), cap.get('move')
mu.mem_write(DATA + 0x100, struct.pack('<2f', 100.0, 200.0)); P8 = DATA + 0x100
mu.mem_write(DATA + 0x110, struct.pack('<I', 7)); P4 = DATA + 0x110
IDS = [0, 5, 200, 255, 300, 379, 1000]
bad = 0; n = 0
def check(name, got, want):
    global bad, n
    n += 1
    if got != want: bad += 1; print('FAIL', name, 'got', got, 'want', want)
for t in IDS:
    for typ, args, nlook in ((1, (t,), 1), (2, (t, P8), 1), (3, (t, P4), 1), (4, (t, P4), 1), (0xC, (t, P4, P4, 1, 0), 1),
                             (0xF, (t, 3, 0, 0), 1), (0x10, (t, P8, 0, 0), 1)):
        ids, _ = dec(enc(typ, *args)); check('order %x troop %d' % (typ, t), ids[:nlook], [t] * nlook)
    for g in IDS + [-1]:
        ids, _ = dec(enc(0xD, t, g, 0, 0)); check('order d %d->%d' % (t, g), ids[:2], [t, g])
        ids, _ = dec(enc(0xE, t, g, P8, 0, 0)); check('order e %d->%d' % (t, g), ids[:2], [t, g])
        _, mv = dec(enc(0x15, 2, P8, t, g)); check('order 15 %d->%d' % (t, g), mv, (t, g))
    # order 7 (ability): troop, ability slot, unit A, object, unit B, object, mission target, ...
    for ua, ub in ((300, 0), (0, 379), (-1, -1), (255, 254)):
        blk = DATA + 0x800; mu.mem_write(blk, bytes(0x40)); mu.mem_write(blk, b'\x02')
        w32(blk + 4, unit(0, ua) if ua >= 0 else 0); w32(blk + 12, unit(1, ub) if ub >= 0 else 0)
        pkt = enc(7, t, blk); ids, _ = dec(pkt)
        want = [x for x in (ua, ub) if x >= 0]                    # "none" units are not looked up (the -1 check now works)
        check('order 7 units %d %d' % (ua, ub), ids[:len(want)], want)
        check('order 7 troop %d' % t, cap.get('t7'), t)
# The same-turn merge 0x758030 is only called from the writer's own local-queue branch (0x756104..0x756224). Our patch at
# 0x756088 (jne -> nop nop) sends every order through the command manager's vt[1] (the lockstep ls_add), so that branch -
# and the merger - never run in our build. (The merger also reads the new order's type from past the copied packet, i.e.
# uninitialised stack, in the original game.) Its TEST48 16-bit change only keeps it consistent. Check the bypass is there:
check('writer bypasses the merge branch (0x756088 = nop nop)', bytes(mu.mem_read(0x756088, 2)), b'\x90\x90')
print('orders written and read back: %d checks, %d problems' % (n, bad))
# packet layout spot check: order 0xC for troop 379 = type, 0x017B, 7, 7, 1, 0
print('order 0xC packet for troop 379:', enc(0xC, 379, P4, P4, 1, 0).hex())
sys.exit(1 if bad else 0)
