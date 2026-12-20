"""t47 - Test 61c crash fixes, on the built exe's real code.
am_guard (0x898E90, CStrAniObject::HandleMessage entry): 5 minidumps of 2026-12-19 (6-player IceStorm / 3-player Ruin Randomiser)
crashed in CStrAniSampledKeyFrame::SamplePosition 0x8937E3 - message 0x3F0 asked for motion 121-124 (the human K2As' big-hit
slot 0x14) of a skeleton with fewer motions. A fake 92-motion skeleton "C_ORC.SAF" (its track 122 slot holds a bad pointer, as in
the dumps): 0x3F0 / 0x3E8 / 0x44D with 122 -> motion 0, 0x44E / 0x44F -> -1 (none); in-range and negative values pass unchanged;
am_bad is told (message, motion, skeleton). On the unpatched exe the 0x3F0 call faults (the crash).
mm_guard (0x43DCA4, K2LayerMiniMap::UpdateTacticalMapInput; minidump 2026-12-16): no troop -> the function's own exit, ret 0xC."""
import os, struct, subprocess, sys
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
PATCHED = 'Heroes_MP' in EXE
NM = {}
if PATCHED:
    NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
          capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
B = 0x2E000000; mu.mem_map(B, 0x200000)
OBJ, SET, BONE, TR, LEN, KF0, NAME = B, B + 0x1000, B + 0x2000, B + 0x4000, B + 0x5000, B + 0x6000, B + 0x1018
w32(OBJ + 0x7C, SET); w32(SET + 4, 92); w32(SET + 0xC, BONE); w32(SET + 0x14, LEN); mu.mem_write(NAME, b'C_ORC.SAF\0')
w32(BONE + 0x210, 92); w32(BONE + 0x310, TR)
for m in range(92): w32(TR + 4 * m, KF0); w32(LEN + 4 * m, 100 + m)
w32(TR + 4 * 122, 6); w32(LEN + 4 * 122, 6)            # past the end: what the dumps read (ecx = 2 / 6 / 0x22)
w32(KF0 + 4, 0)                                         # a keyframe track with no keys: the sampler falls back to the bind pose
wf(BONE + 0x2D4, [1.0, 2.0, 3.0])
calls = []
if PATCHED:
    AB = NM['am_bad']
    def hk(uc, a, s, u):
        sp = uc.reg_read(UC_X86_REG_ESP); calls.append((r32(sp + 4), r32(sp + 8), r32(sp + 12)))
        uc.reg_write(UC_X86_REG_ESP, sp + 4); uc.reg_write(UC_X86_REG_EIP, r32(sp))
    mu.hook_add(UC_HOOK_CODE, hk, begin=AB, end=AB)
OUT = B + 0x8000; T = B + 0x8100; wf(T, [0.5])
def msg(m, a, b=T, c=OUT):
    try: r = call(0x898E90, [m, a & 0xFFFFFFFF, b, c], ecx=OBJ); return r
    except UcError as e: return ('fault', str(e))
r = msg(0x3F0, 122)
check('0x3F0 motion 122 (92 motions): no fault, bind position out, ret 0x10, registers kept', (r if r[0] == 'fault' else r[1:], rf(OUT, 3)), ((16, True), [1.0, 2.0, 3.0]))
if not PATCHED: print('unpatched exe: %d checks, %d problems (expected: the 0x3F0 fault)' % (n, bad)); sys.exit(1 if bad else 0)
check('  am_bad told: message 0x3F0, motion 122, the skeleton', calls[-1:], [(0x3F0, 122, SET)])
r = msg(0x3E8, 122); check('0x3E8 motion 122 -> length of motion 0', r[0], 100)
r = msg(0x3E8, 10); check('0x3E8 motion 10 -> its own length', r[0], 110)
k = len(calls); msg(0x3E8, 91); check('0x3E8 motion 91 (the last): no guard call', len(calls), k)
msg(0x44D, 122, T); check('0x44D motion 122 -> main motion 0', r32(OBJ + 0x80), 0)
msg(0x44D, 5, T); check('0x44D motion 5 -> 5', r32(OBJ + 0x80), 5)
msg(0x44D, -1, T); check('0x44D motion -1 left as sent', r32(OBJ + 0x80), 0xFFFFFFFF)
msg(0x44E, 122, T); check('0x44E motion 122 -> blend motion -1 (none)', r32(OBJ + 0x88), 0xFFFFFFFF)
msg(0x44E, 7, T); check('0x44E motion 7 -> 7', r32(OBJ + 0x88), 7)
k = len(calls); msg(0x44E, -1, T); check('0x44E motion -1 -> -1, no guard call', (r32(OBJ + 0x88), len(calls)), (0xFFFFFFFF, k))
wf(T, [0.25]); wf(T + 4, [0.75]); msg(0x44F, 200, T, T + 4); check('0x44F motion 200 -> control motion -1', r32(OBJ + 0x90), 0xFFFFFFFF)
k = len(calls); msg(0x3F0, 30); check('0x3F0 motion 30: passes, no guard call', (rf(OUT, 3), len(calls)), ([1.0, 2.0, 3.0], k))
w32(OBJ + 0x7C, 0); k = len(calls); r = msg(0x3EB, 0)
w32(OBJ + 0x7C, SET)
check('other messages untouched (0x3EB = the skeleton motion count)', msg(0x3EB, 0)[0], 92)
check('am_bad calls: 0x3F0, 0x3E8, 0x44D, 0x44E, 0x44F (5)', [c[0] for c in calls], [0x3F0, 0x3E8, 0x44D, 0x44E, 0x44F])
# mm_guard: run from the patched site with a frame as UpdateTacticalMapInput's
L = B + 0x10000; w32(L + 0x7B0, 0)
FR = STK + 0x70000; w32(FR, 0x12345678); w32(FR + 4, RET)
mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x48); mu.reg_write(UC_X86_REG_ECX, L)
try: mu.emu_start(0x43DCA4, RET, count=1000); ok = True
except UcError as e: ok = str(e)
check('mm_guard: no troop -> the function\'s exit (pop ebp, ret 0xC)', (ok, mu.reg_read(UC_X86_REG_ESP) - FR, mu.reg_read(UC_X86_REG_EBP)), (True, 8 + 0xC, 0x12345678))
TRP = B + 0x11000; w32(L + 0x7B0, TRP); wf(TRP + 0x1910, [5.0])
mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x48); mu.reg_write(UC_X86_REG_ECX, L)
try: mu.emu_start(0x43DCA4, 0x43DCAF, count=1000); ok = True
except UcError as e: ok = str(e)
check('mm_guard: a troop -> its value read (0x431EE0) and back at 0x43DCAF, stack as before', (ok, FR - 0x48 - mu.reg_read(UC_X86_REG_ESP)), (True, 0))
print('animation guard: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
