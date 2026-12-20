"""t25 - Test 54 Javelineers (job 68): the game's cut javelin soldier (character 9) restored on the archer class. The built exe's
real code on the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 68 = Archer (0) + the skirmisher changes (fast, range 3500, missile 30, light armour 110 %, 5x4); JobInfo
             place col 7 row 2 of the human tree (free, no link line through it), Melee 3 + Ranged 8, tag, picture;
             AbilityByJob 68 = none (Test 64f; was Fire at Will); WorldMap_TroopInfo 68 = spear item + light armour; names;
  mauler.c:  jv_pool (a Javelineer troop's arrow pool flies the javelin 310, everyone else the arrow 0x13);
  files:     assets/javelin/units (C_HUMAN.SAF = the Maulers' 0-155 + 156-160, C_HUMAN_JAVELIN.K2A, the javelin meshes, WeaponList).
  (character 9's CharInfo / UnitUVID rows, factory, archer tests, pictures: t23; the spear -> javelin slot swap: t24)
usage: t25_javelin.py [SOX_DIR]"""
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
# ---- TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows 56-68', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # + Dwarven Cannoneers 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)   # Test 55: + Spellswords 69
ar_, jv = list(rows[0]), list(rows[68])
want = ar_[:]; want[0] = 68
for c, v in {2: 140, 6: 2500, 7: 3500, 8: 800, 11: 30, 14: 110, 15: 110, 16: 110, 27: 5, 28: 4}.items(): want[c] = v
check('TroopInfo 68 = Archer with the skirmisher changes', jv, want)
check('TroopInfo 68: archer class, range 3500 (< Sand-Stalkers 5000 < Archer 7000), missile 30 (> Longbow 26 > Archer 20), faster (140 > 130), 20 soldiers',
      (jv[1], jv[7], rows[66][7], ar_[7], jv[11], rows[1][11], ar_[11], jv[2], ar_[2], jv[27] * jv[28]), (1, 3500, 5000, 7000, 30, 26, 20, 140, 130, 20))
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[68]
check('JobInfo 68: col 6 row 2 under the Ballista (USER 2026-12-18), no links, Melee 3 + Ranged 8, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (6, 2, (-1,) * 8, (0, 3, 1, 8, -1, -1), '@(J_Javelin)', 'IL_job_J_Javelin.tga'))
hu = {k: ff for k, (ff, _, _) in jr.items() if k < 18 and k != 15 or k in (56, 57, 65, 67)}
check('human tree: nothing else on col 7 row 2', [k for k, ff in hu.items() if ff[1:3] == (7, 2)], [])
segs = []; jobpos = {(ff[1], ff[2]) for ff in hu.values()}
for a, fa in hu.items():
    for b in fa[3:11]:
        if b in hu: segs.append(((fa[1], fa[2]), (hu[b][1], hu[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in jobpos
check('human tree: no link line through col 7 row 2', [sg for sg in segs if on(sg, (7, 2))], [])
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
arw = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 68: no abilities (USER 2026-12-19: no archer abilities); Archer 0 unchanged (Fire Arrow, Direct Arrow, Fire at Will)', (arw[68][1:], arw[0][1:]), ((-1, -1, -1, -1, -1), (8, 9, 10, -1, -1)))
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 68: spear item (5), no second weapon, light armour 15-16 (the Archer\'s)', (wr[68][1:], wr[0][5:7]), ((5, -1, -1, -1, 15, 16), (15, 16)))
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 68: break
check('TroopInfo_ENG 68', names.get(68), 'Javelineers')
# ---- jv_pool
FR = B + 0x200000; POOL = B + 0x201000; TR = B + 0x202000
STOP = {}
def jvp(troop, job):
    w32(FR - 0x14, POOL); w32(FR - 0x10, 0x55); w32(POOL, troop)
    if troop: w32(troop + 0x1890, job)
    mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); STOP.clear()
    h_ = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (STOP.__setitem__('at', a), uc.emu_stop()), begin=0x691465, end=0x691465)
    mu.emu_start(NM['jv_pool'], RET, count=200); mu.hook_del(h_)
    e = mu.reg_read(UC_X86_REG_ESP)
    return STOP.get('at'), r32(e), mu.reg_read(UC_X86_REG_ECX), e == STK + 0x80000 - 4
check('jv_pool: a Javelineer troop (job 68) -> javelin mesh 310, back at 0x691465 with ecx = the index', jvp(TR, 68), (0x691465, 310, 0x55, True))
check('jv_pool: Archers / Longbows / Sand-Stalkers / Elf Rangers keep the arrow 0x13', [jvp(TR, j_)[1] for j_ in (0, 1, 18, 65, 66)], [0x13] * 5)
check('jv_pool: no troop -> the arrow', jvp(0, 0)[:2], (0x691465, 0x13))
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x691460, 8), 0x691460))
check('exe: 0x691460 -> jv_pool; the K2Arrow call after it unchanged', (i0.mnemonic, int(i0.op_str, 16), rd(0x691465, 13).hex()), ('jmp', NM['jv_pool'], '518b55ec528b4ddce82e210000'))
# ---- files
ROOT = os.path.join(HERE, '../..')
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import javelin_gen as jg, orc_archer_gen as og, pack, saf, numpy as np
A = os.path.join(ROOT, 'assets/javelin/units'); M_ = os.path.join(ROOT, 'assets/mauler/units')
mb = open(os.path.join(M_, 'C_HUMAN.SAF'), 'rb').read(); nb_ = open(os.path.join(A, 'C_HUMAN.SAF'), 'rb').read()
na0, _, r0 = og.saf_raw(mb); na1, _, r1 = og.saf_raw(nb_)
check('C_HUMAN.SAF: the Maulers\' 156 motions byte-identical + 5', (na0, na1, all(a[1] == b[1] and a[2][:156] == b[2][:156] for a, b in zip(r0, r1)), nb_[:0x20] == mb[:0x20]), (156, 161, True, True))
fr, H = saf.read_saf(nb_)
fw = lambda m, f: saf.pose(H, m, f)
check('javelin point forward (+Z) in the carry (stand 12, run 14) and the cocked poses (157 rolled, 159 wind-up, 160 at release)',
      [bool(fw(m, f)['Bip01 R Hand'][1, 2] > 0.5) for m, f in ((12, 0), (14, 5), (157, 0), (159, 0), (160, jg.REL))], [True] * 5)
check('the game\'s 99 had it backwards (why the hand is rolled)', bool(fw(99, 0)['Bip01 R Hand'][1, 2] < -0.5), True)
check('throw stays in place (no lunge): root x / z of 160 constant', float(np.abs(np.array([fw(160, f)['Bip01'][3, [0, 2]] for f in range(fr[160])]) - fw(160, 0)['Bip01'][3, [0, 2]]).max()) < 1e-3, True)
k = og.read_k2a(open(os.path.join(A, 'C_HUMAN_JAVELIN.K2A'), 'rb').read()); ka = og.read_k2a(open('/tmp/ua/Units/C_HUMAN_ARCHER.K2A', 'rb').read())
check('K2A: equipment sword (9, right hand, hidden) + javelin (308, right hand, shown); preload the flying javelin 310', ([hex(x) for x in k['eq']], k['mesh']), (['0x9000f', '0x134800f'], [310]))
check('K2A: every motion inside the 161', max(og.motions_of(k)), 160)
check('K2A: every slot the archer has is filled', [s for s in range(60) if ka['slots'][s] and not k['slots'][s]], [])
ops = lambda vs: [(e[0] | e[1] << 8, struct.unpack_from('<b', e, 3)[0], struct.unpack_from('<4i', e, 4)) for ln, ev in vs for e in ev]
mot = lambda vs: [o[2][0] for o in ops(vs) if o[1] == 0]
check('K2A: shooting sequence 0x24 ready 156 -> 0x25 cocked loop 157 -> 0x26 draw 158 (2) -> 0x27 hold 159 (2) -> 0x28 throw 160 (2)',
      [mot(k['slots'][s]) for s in range(0x24, 0x29)], [[156], [157], [158, 158], [159, 159], [160, 160]])
t28 = ops(k['slots'][0x28][:1])
check('K2A 0x28: swing sound, LAUNCH from the right hand (bone 15) at the release frame, javelin hidden then, a new one shown at %d' % jg.SHOW,
      [(f_, op) for f_, op, p_ in t28], [(0, 0), (jg.REL - 2, 1), (jg.REL, 0x1D), (jg.REL, 0x1A), (jg.SHOW, 0x19)])
lo = struct.unpack('<8h', struct.pack('<4i', *[p_ for f_, op, p_ in t28 if op == 0x1D][0]))
check('K2A 0x28: launch point ahead of the body at hand height (x small, y 100-200, z > 50), bone 15', (abs(lo[0]) < 60, 100 < lo[1] < 200, lo[2] > 50, lo[3]), (True, True, True, 15))
check('K2A: chains 0x24 -> 0x25, 0x26 (v) -> 0x27 (v); loops in 0x25 / 0x27',
      ([p_[:2] for f_, op, p_ in ops(k['slots'][0x24]) if op == 8], [[p_[:2] for f_, op, p_ in ops([v]) if op == 8] for v in k['slots'][0x26]], [op for f_, op, p_ in ops(k['slots'][0x25]) if op == 5], [len([1 for f_, op, p_ in ops([v]) if op == 5]) for v in k['slots'][0x27]]),
      ([(0x25, 0)], [[(0x27, 0)], [(0x27, 1)]], [5], [1, 1]))
check('K2A: moves 0x00-0x08 and 0x24-0x26 show the javelin (slot 1) at frame 0', [s for s in list(range(9)) + [0x24, 0x25, 0x26] if not all((0, 0x19) in [(f_, op) for f_, op, p_ in ops([v])] for v in k['slots'][s])], [])
check('K2A: switch to the sword set hides the javelin and switches model; back shows it', ([(f_, op) for f_, op, p_ in ops(k['slots'][0x23])], [(f_, op) for f_, op, p_ in ops(k['slots'][0x22])]), ([(0, 0), (6, 0x1A), (18, 0x10)], [(0, 0), (6, 0x19)]))
check('K2A: deaths 0x1A-0x1E end the unit', [s for s in range(0x1A, 0x1F) if not all(0x0D in [op for f_, op, p_ in ops([v])] for v in k['slots'][s])], [])
check('K2A: no arrow / bow meshes attached (16, 19, 11)', [p_[0] for s in range(60) for f_, op, p_ in ops(k['slots'][s]) if op == 0x0A and p_[0] in (16, 19, 11)], [])
from elf_gen import walk
P = pack.Pack('/mnt/user-data/uploads/data1.dat')
for gm, om, gf, of in jg.JH:
    o = open(os.path.join(A, of + '.SMFX'), 'rb').read(); g = P.read(gf + '.SMFX')
    w0, _ = walk(g); w1, _ = walk(o)
    v0 = np.frombuffer(g[w0[0]['vb_off']:w0[0]['vb_off'] + w0[0]['V'] * w0[0]['stride']], np.float32).reshape(w0[0]['V'], -1)
    v1 = np.frombuffer(o[w1[0]['vb_off']:w1[0]['vb_off'] + w1[0]['V'] * w1[0]['stride']], np.float32).reshape(w1[0]['V'], -1)
    head = v0[:, 1] >= jg.HEAD_Y
    ln_ = float(v1[:, 1].max() - v1[:, 1].min()); sh_ = float(v1[:, 1].min() - (v0[:, 1].min() * jg.SHAFT_K))
    check('%s (%d): shaft x %.3f, head x %.2f lengthwise; about the soldier\'s height (178) or a little more (USER: 1-2 m), was 236' % (of, om, jg.SHAFT_K, jg.HEAD_K),
          (np.allclose(v1[head, 1] - sh_, jg.HEAD_Y * jg.SHAFT_K + (v0[head, 1] - jg.HEAD_Y) * jg.HEAD_K, atol=1e-3), np.allclose(v1[~head, 1] - sh_, v0[~head, 1] * jg.SHAFT_K, atol=1e-3), 178 <= ln_ <= 200), (True, True, True))
    check('%s: gripped 40 %% up from the butt' % of, round(float(-v1[:, 1].min() / ln_), 2), jg.GRIP)
fj = open(os.path.join(A, jg.JP_FILE + '.SMFX'), 'rb').read(); w2, _ = walk(fj)
v2 = np.frombuffer(fj[w2[0]['vb_off']:w2[0]['vb_off'] + w2[0]['V'] * w2[0]['stride']], np.float32).reshape(w2[0]['V'], -1)
ar = P.read('E_HU_AR_R.SMFX'); wa, _ = walk(ar)
va = np.frombuffer(ar[wa[0]['vb_off']:wa[0]['vb_off'] + wa[0]['V'] * wa[0]['stride']], np.float32).reshape(wa[0]['V'], -1)
check('flying javelin laid out like the arrow: point at z 0, shaft along -z', (round(float(v2[:, 2].max()), 3), -200 < float(v2[:, 2].min()) < -170, abs(float(va[:, 2].max())) < 0.1, float(va[:, 2].min()) < -100), (0.0, True, True, True))
lines = lambda b: b.decode('latin1').replace('\r\n', '\n').strip().split('\n')
mw = lines(open(os.path.join(M_, 'WeaponList.txt'), 'rb').read()); nw = lines(open(os.path.join(A, 'WeaponList.txt'), 'rb').read())
check('WeaponList.txt: the Maulers\' (+ their axes 311-313, Test 55) + 308-310', (nw[0], nw[1:-3] == mw[1:], nw[-3:]), ('169', True, ['308\tE_HU_JV_R.SMF', '309\tE_HU_JV2_R.SMF', '310\tE_HU_JV_AR.SMF']))
print('javelineers: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
