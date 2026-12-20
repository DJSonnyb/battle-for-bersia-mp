"""t54 - hidden walls (USER 2026-12-20 10:25: "nokinsus map is still crashing with the trigger"). Nokinsu's 45_wall_maria hides 8
Ecclesia wall pieces (ACT_HIDE_PROP); the game deleted their views but its list of always-drawn prop views (std::list at 0xA778AC)
kept the freed pointers and the next frame called through one (dump: DEP at 0x9F1408 from 0x84F02A). The built exe's real
~K2AlwaysDrawPropView (0x853ED0 -> pv_dtor), on lists laid out as the game's (head node, size; node next / prev / view):
  - the view's node is unlinked and handed to the game's node free (0x854660, ecx = the list), the size goes down by one;
  - the other views stay, in order, both ways round the ring;
  - a view in the list twice loses both; a view not in it (or an emptied list) changes nothing;
  - the base destructor 0x853FB0 still runs, once, with ecx = the view; registers and stack as the game's;
  - through the real scalar deleting destructors (K2AlwaysDrawPropView 0x854150, K2CastleGateView 0x8541B0) too;
  - every destructor of the always-drawn views calls 0x853ED0 (walls 0x86A021, gates, ...), and 0x853ED0 jumps to pv_dtor.
The ground (hp_open at 0x4BC520, in the prop removal once the prop is found):
  - an intact K2CastleWall runs the game's collapse from 0x5931DC (after its view message) in a frame as the game's ([ebp-4] = the
    wall, 0x70 of locals); a collapsed one (+0x38) is left alone;
  - a K2CastleGate that isn't open gives its mesh back (0x595A70, ecx = [0xA62334], the gate's +0x44) and is marked open; an open
    one is left alone; any other prop changes nothing;
  - at exit (0x9877C0) the list's own destructor runs, then its head pointer is 0, so a view destroyed later walks nothing;
  - the removal goes on as the game's: eax = [ebp-4] + 0x3C at 0x4BC526, every other register and the stack as they were."""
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
L = 0xA778AC
freed, based = [], []
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def hook(uc, a, size, u):
    s = sp(); ra = r32(s)
    if a == 0x854660:                      # list node free (thiscall, 1 arg)
        freed.append((mu.reg_read(UC_X86_REG_ECX), r32(s + 4))); mu.reg_write(UC_X86_REG_ESP, s + 8)
    elif a == 0x853FB0:                    # base destructor (thiscall, no args)
        based.append(mu.reg_read(UC_X86_REG_ECX)); mu.reg_write(UC_X86_REG_ESP, s + 4)
    elif a == 0x8D5EB8:                    # operator delete (cdecl)
        mu.reg_write(UC_X86_REG_ESP, s + 4)
    else: return
    mu.reg_write(UC_X86_REG_EIP, ra)
for x in (0x854660, 0x853FB0, 0x8D5EB8): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
H = HEAP + 0x1000; NODES = HEAP + 0x2000; VIEWS = HEAP + 0x8000
def build(views):
    w32(H, 0); w32(H + 4, 0)
    prev = H; nodes = []
    for i, v in enumerate(views):
        nd = NODES + i * 0x10; w32(nd + 8, v); w32(prev, nd); w32(nd + 4, prev); prev = nd; nodes.append(nd)
    w32(prev, H); w32(H + 4, prev)
    w32(L, H); w32(L + 4, len(views))
    return nodes
def walk():
    fw, a = [], r32(H)
    while a != H and len(fw) < 500: fw.append(r32(a + 8)); a = r32(a)
    bw, a = [], r32(H + 4)
    while a != H and len(bw) < 500: bw.append(r32(a + 8)); a = r32(a + 4)
    return fw, bw[::-1], r32(L + 4)
V = [VIEWS + i * 0x100 for i in range(5)]
def dtor(view, fn=0x853ED0, args=()):
    freed.clear(); based.clear()
    return call(fn, list(args), ecx=view)

check('0x853ED0 jumps to pv_dtor', bytes(mu.mem_read(0x853ED0, 5)), b'\xe9' + struct.pack('<i', NM['pv_dtor'] - 0x853ED5))
for site in (0x84F85F, 0x853F1A, 0x853F3A, 0x85415A, 0x86A021):
    check('destructor at %X calls 0x853ED0' % site, bytes(mu.mem_read(site, 5)), b'\xe8' + struct.pack('<i', 0x853ED0 - site - 5))

nd = build(V[:3]); r = dtor(V[1])
check('middle view: list', walk(), ([V[0], V[2]], [V[0], V[2]], 2))
check('middle view: node freed by the game', freed, [(L, nd[1])])
check('middle view: base destructor once, ecx = view', based, [V[1]])
check('middle view: stack and registers', r[1:], (0, True))
nd = build(V[:3]); dtor(V[0]); check('first view', (walk(), freed), (([V[1], V[2]], [V[1], V[2]], 2), [(L, nd[0])]))
nd = build(V[:3]); dtor(V[2]); check('last view', (walk(), freed), (([V[0], V[1]], [V[0], V[1]], 2), [(L, nd[2])]))
nd = build([V[0]]); dtor(V[0]); check('only view', (walk(), freed), (([], [], 0), [(L, nd[0])]))
nd = build([V[0], V[3], V[1], V[3]]); dtor(V[3]); check('view listed twice', (walk(), freed), (([V[0], V[1]], [V[0], V[1]], 2), [(L, nd[1]), (L, nd[3])]))
nd = build(V[:3]); dtor(V[4]); check('view not in the list', (walk(), freed, based), (([V[0], V[1], V[2]], [V[0], V[1], V[2]], 3), [], [V[4]]))
build([]); dtor(V[0]); check('emptied list', (walk(), freed, based), (([], [], 0), [], [V[0]]))
w32(L, 0); w32(L + 4, 0); r = dtor(V[0]); check('no list yet', (r32(L), freed, based, r[1:]), (0, [], [V[0]], (0, True)))
# the real scalar deleting destructors (flag 0: no delete)
for fn, nm in ((0x854150, 'K2AlwaysDrawPropView'), (0x8541B0, 'K2CastleGateView')):
    nd = build(V[:4]); r = dtor(V[2], fn, (0,))
    check(nm + ' scalar deleting destructor', (walk(), freed, based, r[0], r[1], r[2]), (([V[0], V[1], V[3]], [V[0], V[1], V[3]], 3), [(L, nd[2])], [V[2]], V[2], 4, True))
# Nokinsu's map: 8 walls hidden one after another out of a list of 73 - the list keeps the other 65, nothing dangling
W = [VIEWS + 0x1000 + i * 0x40 for i in range(73)]
nd = build(W); f = []
for k in range(65, 73): dtor(W[k]); f += freed
fw, bw, cnt = walk()
check('45_wall_maria: 8 hidden walls leave the list', (fw == W[:65], bw == fw, cnt, len(f)), (True, True, 65, 8))

# ---- the ground
WORLD = HEAP + 0x20000; w32(0xA62334, WORLD)
navb, col = [], []
def hook2(uc, a, size, u):
    s = sp()
    if a == 0x595A70:                      # RebuildNavMeshInArea (thiscall, 1 arg)
        navb.append((mu.reg_read(UC_X86_REG_ECX), r32(s + 4))); ra = r32(s); mu.reg_write(UC_X86_REG_ESP, s + 8); mu.reg_write(UC_X86_REG_EIP, ra)
    elif a == 0x5931DC:                    # the collapse after its view message: check the frame, then leave as the game's (al = 1)
        bp = mu.reg_read(UC_X86_REG_EBP); col.append((r32(bp - 4), bp - s, mu.reg_read(UC_X86_REG_ECX)))
        mu.reg_write(UC_X86_REG_ESP, bp + 4); ra = r32(bp + 4); mu.reg_write(UC_X86_REG_EBP, r32(bp)); mu.reg_write(UC_X86_REG_ESP, bp + 8)
        mu.reg_write(UC_X86_REG_EAX, 1); mu.reg_write(UC_X86_REG_EIP, ra)
for x in (0x595A70, 0x5931DC): mu.hook_add(UC_HOOK_CODE, hook2, begin=x, end=x)
check('0x4BC520 jumps to hp_open', bytes(mu.mem_read(0x4BC520, 6)), b'\xe9' + struct.pack('<i', NM['hp_open'] - 0x4BC525) + b'\x90')
OBJ = HEAP + 0x30000; MGR = HEAP + 0x31000
REGS = ((UC_X86_REG_EBX, 0x1111), (UC_X86_REG_ESI, 0x2222), (UC_X86_REG_EDI, 0x3333), (UC_X86_REG_ECX, 0x5555), (UC_X86_REG_EDX, 0x6666))
def remove(vt, flag38=0, state=0):
    mu.mem_write(OBJ, b'\0' * 0x100); w32(OBJ, vt); mu.mem_write(OBJ + 0x38, bytes([flag38])); w32(OBJ + 0x24, state)
    navb.clear(); col.clear()
    bp = STK + 0x60000; w32(bp - 4, MGR); w32(bp - 0xC, OBJ); s0 = bp - 0x38
    mu.reg_write(UC_X86_REG_EBP, bp); mu.reg_write(UC_X86_REG_ESP, s0)
    for r, v in REGS: mu.reg_write(r, v)
    mu.emu_start(0x4BC520, 0x4BC526, count=200000)
    regs = all(mu.reg_read(r) == v for r, v in REGS) and mu.reg_read(UC_X86_REG_EBP) == bp and mu.reg_read(UC_X86_REG_ESP) == s0
    return navb[:], col[:], r32(OBJ + 0x24), mu.reg_read(UC_X86_REG_EAX) == MGR + 0x3C and regs
check('intact wall: the game collapse from 0x5931DC, frame as the game\'s', remove(0x9966C0), ([], [(OBJ, 0x70, OBJ)], 0, True))
check('collapsed wall: left alone', remove(0x9966C0, 1), ([], [], 0, True))
for st in (1, 2, 3): check('gate in state %d: mesh back, open' % st, remove(0x99022C, 0, st), ([(WORLD, OBJ + 0x44)], [], 0, True))
check('open gate: left alone', remove(0x99022C, 0, 0), ([], [], 0, True))
check('broken wall prop / any other prop: nothing', remove(0x9A6C34, 0, 3), ([], [], 3, True))
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
used = [i.address for i in cs.disasm(bytes(mu.mem_read(0x5931DC, 0x5935D8 - 0x5931DC)), 0x5931DC) if any(r in i.op_str for r in ('ebx', 'esi', 'edi'))]
check('the collapse tail (0x5931DC..0x5935D7) uses no ebx / esi / edi (hp_open_c keeps only eax ecx edx for it)', used, [])
# ---- exit: the list's destructor, then no list
check('0x9877C0 jumps to pv_exit', bytes(mu.mem_read(0x9877C0, 5)), b'\xe9' + struct.pack('<i', NM['pv_exit'] - 0x9877C5))
ex = []
def hook3(uc, a, size, u):
    s = sp(); ex.append(mu.reg_read(UC_X86_REG_ECX)); mu.reg_write(UC_X86_REG_ESP, s + 4); mu.reg_write(UC_X86_REG_EIP, r32(s))
mu.hook_add(UC_HOOK_CODE, hook3, begin=0x853E80, end=0x853E80)
build(V[:3]); r = call(0x9877C0, [])
check('exit: the game list destructor (ecx = the list), then head pointer 0', (ex, r32(L), r[1], r[2]), ([L], 0, 0, True))
freed.clear(); based.clear(); r = dtor(V[1]); check('a view destroyed after exit: no list walked, base destructor', (freed, based, r[1:]), ([], [V[1]], (0, True)))
print('%d checks, %d problems' % (n, bad))
