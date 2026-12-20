"""t53 - Invasion state per battle (64g, USER 2026-12-20: CrimsonSpark's crash at wave 6 of a solo Invasion on Spiral after a
4-player IceStorm game - dump 0x4235FA, the wave spawn reading the leader of a troop the map does not have; his netlog: the solo
battle never logged its own Randomiser set-up but its first wave action added 188 copy lines, 251 -> 439 - IceStorm's copies).
  - eq.c stg_fopen: every .stg open clears the Randomiser copies, the variant, the computer heroes, the skip log (stg_colours sets
    them again for a network Invasion);
  - iv_wnull (0x54A91D): a wave line whose troop the battle lacks is skipped (the loop's next-line path 0x54AA12) and logged once;
    a real troop goes on exactly as the game (ecx = the troop, [ebp-0x60] = the troop, back at 0x54A923).
  - (USER 10:00) every added troop in the Randomiser / Roguelike reserve pools and in Map Forge's troop kinds (all three pages).
usage: t53_invstate.py [SOX_DIR]"""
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

rd = lambda va, k: bytes(mu.mem_read(va, k))
src = open(os.path.join(ROOT, 'net/eq.c')).read()
i_ = src.index('KTEXT void *stg_fopen'); body_ = src[i_:src.index('\n}\n', i_)]
line = [l for l in body_.split('\n') if 'tx_load(path)' in l][0]
check('stg_fopen: the .stg branch (every stage open, alone or networked, before stg_colours) clears inv_cpn, inv_var, inv_hn, iv_wn',
      [x in line for x in ('inv_cpn = 0', 'inv_var = 0', 'inv_hn = 0', 'iv_wn = 0')] + [body_.index('tx_load(path)') < body_.index('stg_colours(path')], [True] * 5)
check('exe: 0x54A91D jumps to iv_wnull + NOP', ((0x54A922 + struct.unpack('<i', rd(0x54A91E, 4))[0]) & 0xFFFFFFFF == NM['iv_wnull'], rd(0x54A91D, 1), rd(0x54A922, 1)), (True, b'\xe9', b'\x90'))
# the netlog (ls_log, inlined into iv_wlog): an open handle; GetTickCount -> 0, WriteFile captured
logs = []
def _wf(uc, a, sz, u_):
    s_ = uc.reg_read(UC_X86_REG_ESP); logs.append(bytes(mu.mem_read(r32(s_ + 8), r32(s_ + 12))).decode('latin1').strip())
    uc.reg_write(UC_X86_REG_EAX, 1); uc.reg_write(UC_X86_REG_ESP, s_ + 4 + 0x14); uc.reg_write(UC_X86_REG_EIP, r32(s_))
w32(NM['ls_logh'], 0x66); w32(0x9881A4, STUBS + 0x40); w32(0x988140, STUBS + 0x50)
_h = mu.hook_add(UC_HOOK_CODE, _wf, begin=STUBS + 0x50, end=STUBS + 0x50)
FRM = B + 0x310000
def wn(eax, k):
    w32(FRM - 0x54, k); w32(FRM - 0x60, 0x5A5A); sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_)
    for r_, v_ in {UC_X86_REG_EBP: FRM, UC_X86_REG_EAX: eax, UC_X86_REG_ECX: 0x1111, UC_X86_REG_EBX: 0x2222}.items(): mu.reg_write(r_, v_)
    hit = {}
    def h(uc, a, sz, u_): hit['at'] = a; uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, h, begin=x, end=x) for x in (0x54A923, 0x54AA12)]
    mu.emu_start(NM['iv_wnull'], 0, count=2000000)
    for x in hs: mu.hook_del(x)
    return hit.get('at'), mu.reg_read(UC_X86_REG_ESP) == sp_, r32(FRM - 0x60), mu.reg_read(UC_X86_REG_ECX), mu.reg_read(UC_X86_REG_EBX)
w32(NM['iv_wn'], 0)
res = [wn(0x7000, 5), wn(0, 300), wn(0, 301), wn(0, 302), wn(0, 303), wn(0, 304)]
check('iv_wnull: a troop -> on to 0x54A923 with ecx / [ebp-0x60] = it; none -> 0x54AA12 (next line), [ebp-0x60] = 0, registers kept; stack kept',
      [r[:3] + (r[3] if r[0] == 0x54A923 else None, r[4]) for r in res],
      [(0x54A923, True, 0x7000, 0x7000, 0x2222)] + [(0x54AA12, True, 0, None, 0x2222)] * 5)
check('iv_wnull: logged once per missing troop, at most 4 lines a battle', ([l.split('] ', 1)[-1] for l in logs], r32(NM['iv_wn'])),
      (['invasion: wave line names troop %d, which this map does not have - skipped' % k for k in (300, 301, 302, 303)], 5))
mu.hook_del(_h)
# 64g (USER 10:00: "are all the new units added to the Randomiser list and map forge?")
import re as _re, base64
pools = {nm_: [int(x) for x in _re.search(r'static const unsigned char %s\[\] = \{([^}]*)\}' % nm_, src).group(1).replace('\n', ' ').split(',')] for nm_ in ('inv_rpool', 'inv_pool')}
check('Randomiser pool (inv_rpool) and Roguelike reserve pool (inv_pool): every added troop 56-60 and 65-74 (61-64 = Encablossa copies of 38-40 / 55, in as the originals); no work troops (10, 11, 28) in the Randomiser',
      ([j for j in list(range(56, 61)) + list(range(65, 75)) if j not in pools['inv_rpool']], [j for j in list(range(56, 61)) + list(range(65, 75)) if j not in pools['inv_pool']], [j for j in (10, 11, 28) if j in pools['inv_rpool']], all(38 in pools['inv_rpool'] and x in pools['inv_rpool'] for x in (39, 40, 55))),
      ([], [], [], True))
sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.environ['KUF_ENCA'] = '1'; import jobs_gen as JG
tk = dict(_re.findall(r"^  (\d+): '([^']*)'", open(os.path.join(ROOT, 'tools/map-editor/troopkinds.js')).read(), _re.M))
ti = table('TroopInfo.sox'); tic = struct.unpack_from('<i', ti, 4)[0]; trows = {struct.unpack_from('<i', ti, 8 + 148 * i)[0]: struct.unpack_from('<37i', ti, 8 + 148 * i) for i in range(tic)}
got = []; want = []
for x in JG.NEWJOBS:
    r_ = base64.b64decode(tk.get(str(x['id']), '')) if str(x['id']) in tk else b''
    got.append((x['id'], len(r_), struct.unpack_from('<i', r_, 0x1c4)[0] if r_ else None, struct.unpack_from('<h', r_, 0x194)[0] if r_ else None,
                struct.unpack_from('<2i', r_, 0x198) if r_ else None, struct.unpack_from('<i', r_, 0x1c8)[0] if r_ else None))
    want.append((x['id'], 0x224, x['id'], x['ch'], (trows[x['id']][27], trows[x['id']][28]), trows[x['id']][1]))
check('Map Forge troop kinds: every added job 56-74 has a record - its job, soldier character, formation (TroopInfo cols / rows) and troop type (TroopInfo col 1: the Scorpion Catapult 9)', got, want)
for f_ in ('Bersia_Map_Forge.html', 'bersia-map-forge.html', 'test.html'):
    h_ = open(os.path.join(ROOT, 'tools/map-editor', f_)).read()
    check('Map Forge %s: the troop kinds as troopkinds.js, the names list ends with the Scorpion Catapult' % f_, (all(("  %s: '%s'," % (k, v)) in h_ for k, v in tk.items()), "'Dwarven Cannoneers','Scorpion Catapult'];" in h_), (True, True))
print('invasion state: %d checks, %d problems' % (n, bad))
