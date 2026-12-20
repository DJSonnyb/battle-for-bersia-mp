"""t20 - TEST50d Ellen keeps her sword. Runs the built exe's code through the patched vtables: slot 3 of K2PlayerEllenView
(0x9A6B04) and of K2EllenView (0x9A6344) must reach net ell_upd_p / ell_upd_o, call the original update (0x84E290 /
0x83EA70, stubbed and recorded) and then repair with the game's own pair 0x828FC0 + 0x828DB0 (stubbed, recorded) only when:
  - she is not in a bow move (player +0x58 not 0x10 / 0x2C / 0x33), and
  - the spawn-attached equipment (slot 0, sword: flag set) is not among the attached meshes (player +0xAC: mesh, bone,
    handle x 3), or a non-spawn one (slot 1, bow) is still attached.
Equipment comes from the view message 0x49 (vtable slot 2 of player +0x3C, stubbed: returns Ellen's two slots)."""
import struct, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
B = 0x2E000000; mu.mem_map(B, 0x100000)
VIEW, PL, OBJ, OVT, EQ = B, B + 0x1000, B + 0x2000, B + 0x3000, B + 0x4000
MSG = B + 0x5000; mu.mem_write(MSG, b'\xc3')
n = bad = 0
def check(what, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', what, 'got', got, 'want', want)
calls = []
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def hook(uc, a, size, u):
    ecx = mu.reg_read(UC_X86_REG_ECX)
    if a in (0x84E290, 0x83EA70): calls.append(('upd', a, ecx)); ret(0, 0)
    elif a == 0x828FC0: calls.append(('clear', ecx)); ret(0, 0)
    elif a == 0x828DB0: calls.append(('attach', ecx)); ret(0, 0)
    elif a == MSG:
        args = [r32(sp() + 4 + 4 * i) for i in range(5)]
        calls.append(('msg', ecx, tuple(args))); ret(EQ, 20)
for x in (0x84E290, 0x83EA70, 0x828FC0, 0x828DB0, MSG): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
# Ellen's equipment (C_ELLEN.K2A: slot 0 sword mesh 200 bone 23 flag 8 -> attach at spawn; slot 1 bow mesh 246 bone 19, no flag)
mu.mem_write(EQ, struct.pack('<iihBB', 0, 200, 23, 1, 1) + struct.pack('<iihBB', 0, 246, 19, 0, 1) + struct.pack('<iihBB', 0, -1, -1, 0, 0))
w32(VIEW + 8, PL); w32(PL + 0x3C, OBJ); w32(OBJ, OVT); w32(OVT + 8, MSG); w32(PL + 0x50, 0x1234)
def setup(action, att):
    w32(PL + 0x58, action)
    for i in range(3):
        m, b, h = att[i] if i < len(att) else (0, 0, 0)
        mu.mem_write(PL + 0xAC + i * 8, struct.pack('<HHI', m & 0xFFFF, b & 0xFFFF, h))
SWORD, BOW, ARROW = (200, 23, 0x111), (246, 19, 0x222), (16, 23, 0x333)
cases = [   # action, attached meshes, repair expected, name
    (0x24, [SWORD], False, 'walking with the sword'),
    (0x2A, [SWORD], False, 'attack with the sword'),
    (0x24, [], True, 'no weapon after a cut-short bow move (frames 10-16)'),
    (0x14, [BOW], True, 'flinch with the bow still out (cut between frames 17-49)'),
    (0x14, [BOW, ARROW], True, 'bow and arrow still out'),
    (0x24, [SWORD, BOW], True, 'sword back but bow still attached'),
    (0x2C, [], False, 'in the 100 SP move (bow part)'),
    (0x33, [BOW, ARROW], False, 'in the 250 SP special (bow part)'),
    (0x10, [], False, 'in the AI special attack (bow part)'),
    (0x24, [(200, 23, 0)], True, 'sword slot with no handle'),
    (0x24, [(200, 11, 0x111)], True, 'sword on the wrong bone'),
    (0x1A, [], True, 'death after a cut-short bow move'),
]
for vt, orig, nm in ((0x9A6B04, 0x84E290, 'player view'), (0x9A6344, 0x83EA70, 'AI view')):
    fn = r32(vt + 12)
    check(nm + ': slot 3 patched away from the original', fn != orig, True)
    for act, att, want, what in cases:
        setup(act, att); calls.clear()
        call(fn, (), ecx=VIEW)
        check('%s %s: original update first' % (nm, what), calls[:1], [('upd', orig, VIEW)])
        rep = [c for c in calls if c[0] in ('clear', 'attach')]
        check('%s %s: repair' % (nm, what), rep, [('clear', PL), ('attach', PL)] if want else [])
        if act not in (0x10, 0x2C, 0x33):
            check('%s %s: equipment asked with message 0x49' % (nm, what), [c[2] for c in calls if c[0] == 'msg'], [(4, 0x49, 0x1234, 0, 0)])
# no K2A player yet / no message object: nothing happens
w32(VIEW + 8, 0); calls.clear(); call(r32(0x9A6B04 + 12), (), ecx=VIEW); check('no K2A player: only the update', calls, [('upd', 0x84E290, VIEW)])
w32(VIEW + 8, PL); w32(PL + 0x3C, 0); setup(0x24, []); calls.clear(); call(r32(0x9A6344 + 12), (), ecx=VIEW)
check('no message object: only the update', calls, [('upd', 0x83EA70, VIEW)])
print('ellen sword: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
