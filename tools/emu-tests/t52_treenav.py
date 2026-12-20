"""t52 - job tree cursor (USER 2026-12-20 09:41: "the navigation around doesn't follow the cardinal directions properly - ... to get to
the high knights you have to go left at the elf warriors down to the elemental then right"). The built exe's real tn_move (0x6DFBB0)
on tree menus built as the game builds them (each race's job range, its elementals, then the added jobs of that race - tree_ext)
from the JobInfo the game reads (sox_fopen on the game's files):
  - a link in the pressed direction is followed to its own job (links to added jobs were dead keys: 0x6DFCD3 turned their ids into
    "elemental" indexes);
  - otherwise the nearest job that way within 45 degrees (distance along + 2 x off the line), straighter first;
  - every move the game made (a link to a job of the tree's own range, the straight-line search) is unchanged;
  - with the arrow keys alone (N E S W) every job of each tree can be reached from every other;
  - the reported cases: Elf Warrior S -> Arein High Knights and back N, Archer E -> Elf Ranger, Scorpion S -> Scorpion Catapult.
usage: t52_treenav.py [SOX_DIR]"""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
SOX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(open('/tmp/ellscripts/soxdir').read().strip(), 'SOX')
B = 0x2E000000; mu.mem_map(B, 0x400000)
HEAP = [B + 0x100000]; STUBS = B + 0x3F0000
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, k=300): return bytes(mu.mem_read(a, k)).split(b'\0')[0].decode('latin1')
files = {}; opened = {}; captured = []
GTP, WF = STUBS + 0x100, STUBS + 0x200
def hook(uc, a, size, u):
    if a == 0x920B8E:                                                     # fopen(path, mode)
        pth = cstr(arg(0))
        if pth.startswith('C:\\T\\'): ret(0x7777, 0); return
        if pth not in files: ret(0, 0); return
        h = 0x1000 + len(opened); opened[h] = [files[pth], 0]; ret(h, 0)
    elif a == 0x91E4DB:                                                   # fread(buf, 1, n, f)
        buf, k, f = arg(0), arg(2), arg(3); d, pos = opened[f]; c = d[pos:pos + k]; mu.mem_write(buf, c); opened[f][1] += len(c); ret(len(c), 0)
    elif a == 0x91D8BA: ret(0, 0)                                         # fclose
    elif a == 0x8D5E88: k = (arg(0) + 15) & ~15; p = HEAP[0]; HEAP[0] += k; ret(p, 0)
    elif a == GTP: mu.mem_write(arg(1), b'C:\\T\\\0'); ret(5, 8)           # GetTempPathA
    elif a == WF: captured.append(bytes(mu.mem_read(arg(1), arg(2)))); w32(arg(3), arg(2)); ret(1, 0x14)   # WriteFile
    elif a == STUBS: ret(1, 4)                                            # GetModuleHandleA
    elif a == STUBS + 0x10: ret(GTP if cstr(arg(1)) == 'GetTempPathA' else WF, 8)   # GetProcAddress
    elif a == STUBS + 0x20: ret(0x66, 0x1C)                               # CreateFileA
    elif a == STUBS + 0x30: ret(1, 4)                                     # CloseHandle
for x in (0x920B8E, 0x91E4DB, 0x91D8BA, 0x8D5E88, GTP, WF, STUBS, STUBS + 0x10, STUBS + 0x20, STUBS + 0x30):
    mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
mu.mem_write(STUBS, b'\xc3' * 0x300)
w32(0x988170, STUBS); w32(0x98829C, STUBS + 0x10); w32(0x988134, STUBS + 0x20); w32(0x988144, STUBS + 0x30)
def run(fn, args=()):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=50000000)
    return mu.reg_read(UC_X86_REG_EAX)
def table(name):
    path = 'Data\\SOX\\' + name; files[path] = open(os.path.join(SOX, *name.split('\\')), 'rb').read()
    s = HEAP[0]; HEAP[0] += 0x200; mu.mem_write(s, path.encode() + b'\0'); m = HEAP[0]; HEAP[0] += 16; mu.mem_write(m, b'rb\0')
    captured.clear(); h = run(NM['sox_fopen'], (s, m))
    check(name + ': the game opens the rewritten table', h, 0x7777)
    return captured[0] if captured else b''

def sstr(d, p): l = struct.unpack_from('<h', d, p)[0]; return d[p + 2:p + 2 + max(l, 0)].decode('latin1'), p + 2 + max(l, 0)

ROOT = os.path.join(HERE, '../..')
sys.path.insert(0, os.path.join(ROOT, 'tools/looks')); import saf, smfw

j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; JR = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); JR[f[0]] = f
sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.environ['KUF_ENCA'] = '1'; import jobs_gen as JG
TREES = {'human': (0, 17, [43, 44, 45, 46], 0), 'dark elf': (18, 22, [47, 48, 49, 50], 18), 'orc': (23, 34, [51, 52, 53, 54], 23), 'encablossa': (61, 60, [], 61)}
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
def tree(t):
    lo, hi, el, rc = TREES[t]
    return [i for i in list(range(lo, hi + 1)) + el + [x['id'] for x in JG.NEWJOBS if x['race'] == rc] if i in JR and JR[i][1] >= 0]
def game(t, nodes, cur, d):      # the game's move before (links through 0x6DFCD3, then the straight line; nav_id fixed that path)
    lo, hi, el, _ = TREES[t]; f = JR[cur]; ln = f[3 + d]
    if ln != -1:
        tid = ln - (hi + 1) + (el[0] if el else 0) if ln > hi else ln
        return tid if tid in nodes else None
    dx, dy = DIRS[d]; c, r = f[1] + dx, f[2] + dy; mc = max(JR[k][1] for k in nodes); mr = max(JR[k][2] for k in nodes)
    while 0 <= c <= mc and 0 <= r <= mr:
        for k in nodes:
            if (JR[k][1], JR[k][2]) == (c, r): return k
        c += dx; r += dy
    return None
def ref(nodes, cur, d):
    f = JR[cur]; ln = f[3 + d]
    if ln != -1 and ln in nodes: return ln
    dx, dy = DIRS[d]; best = None
    for i, k in enumerate(nodes):
        if k == cur: continue
        ex, ey = JR[k][1] - f[1], JR[k][2] - f[2]
        if dx and dy:
            if ex * dx <= 0 or ey * dy <= 0: continue
            pp = abs(abs(ex) - abs(ey)); sc = abs(ex) + abs(ey) + 2 * pp
        else:
            al = ex * dx + ey * dy; pp = abs(ex * dy - ey * dx)
            if al <= 0 or pp > al: continue
            sc = al + 2 * pp
        if best is None or (sc, pp, i) < best[0]: best = ((sc, pp, i), k)
    return best[1] if best else None
M = B + 0x380000
def build(nodes):
    mu.mem_write(M, b'\0' * 0x1400)
    for i, k in enumerate(nodes):
        e = M + 0x484 + i * 0x34; f = JR[k]
        w32(e, k); mu.mem_write(e + 0xC, struct.pack('<8i', *f[3:11])); mu.mem_write(e + 0x2C, struct.pack('<2i', f[1], f[2]))
    w32(M + 0xFE4, len(nodes))
CALL = B + 0x390000
mu.mem_write(CALL, b'\xb9' + struct.pack('<I', M) + b'\xe8' + struct.pack('<i', NM['tn_move'] - (CALL + 10)) + b'\x90')
def move(nodes, cur, d):
    w32(M + 0x1014, nodes.index(cur)); w32(M + 0x1024, d); w32(M + 0x2000 - 4, 0)
    sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_); mu.emu_start(CALL, CALL + 10, count=200000)
    moved = mu.reg_read(UC_X86_REG_EAX) & 0xFF; to = nodes[r32(M + 0x1014)]
    return (to if moved else None), mu.reg_read(UC_X86_REG_ESP) == sp_, (moved == 0) == (to == cur)
rd = lambda va, k: bytes(mu.mem_read(va, k))
check('exe: 0x6DFBB0 (the tree\'s cursor move) jumps to tn_move + NOP', ((0x6DFBB5 + struct.unpack('<i', rd(0x6DFBB1, 4))[0]) & 0xFFFFFFFF == NM['tn_move'], rd(0x6DFBB0, 1), rd(0x6DFBB5, 1)), (True, b'\xe9', b'\x90'))
RES = {}
for t in TREES:
    nodes = tree(t); build(nodes)
    got = {(k, d): move(nodes, k, d) for k in nodes for d in range(8)}; RES[t] = (nodes, {kd: g[0] for kd, g in got.items()})
    check('%s tree (%d jobs): every node x 8 directions as the reference (link first, else the nearest within 45 deg); stack kept, "moved" matches the cursor' % (t, len(nodes)),
          [(k, d, g) for (k, d), g in got.items() if g != (ref(nodes, k, d), True, True)], [])
    check('%s tree: every move the game made is unchanged' % t, [(k, d) for k in nodes for d in range(8) if game(t, nodes, k, d) is not None and RES[t][1][(k, d)] != game(t, nodes, k, d)], [])
    unr = []
    for s in nodes:
        seen = {s}; st = [s]
        while st:
            k = st.pop()
            for d in (0, 2, 4, 6):
                g = RES[t][1][(k, d)]
                if g is not None and g not in seen: seen.add(g); st.append(g)
        unr += [(s, x) for x in nodes if x not in seen]
    check('%s tree: with the arrow keys alone every job reaches every other' % t, unr, [])
    wrong = []
    for (k, d), g in RES[t][1].items():
        if g is None: continue
        ex, ey = JR[g][1] - JR[k][1], JR[g][2] - JR[k][2]; dx, dy = DIRS[d]
        if (ex * dx < 0 or ey * dy < 0) or (ex * dx + ey * dy) <= 0: wrong.append((k, d, g))
    check('%s tree: no press moves the cursor against the pressed direction' % t, [x for x in wrong if x not in ((12, 6, 8),)], [])   # B.Wing W -> H.Cavalry: the game's own bent link
H = RES['human'][1]; O = RES['orc'][1]
check('the reported cases: Elf Warrior S -> Arein High Knights, High Knights N -> Elf Warrior, Archer E -> Elf Ranger, Infantry W -> Heavy Maulers, Scorpion S -> Scorpion Catapult, Mammoth N -> Scorpion Catapult',
      [H[(57, 4)], H[(71, 0)], H[(0, 2)], H[(2, 6)], O[(29, 4)], O[(30, 0)]], [71, 57, 65, 67, 74, 74])
check('dead presses before -> now somewhere (human / dark elf / orc / encablossa)', [sum(1 for (k, d) in RES[t][1] if d % 2 == 0 and game(t, RES[t][0], k, d) is None and RES[t][1][(k, d)] is not None) for t in TREES], [11, 8, 6, 4])
print('job tree cursor: %d checks, %d problems' % (n, bad))
