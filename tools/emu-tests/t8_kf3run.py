"""Test 40: run moved Community Patch 1.0.3 routines in the built exe and the same routines in her DLL (harness snapshot),
same inputs, compare results bit for bit: Scorpion's 2D normalise, her CRT cos / sin (SSE2 path), the float/double class
tests, and our stand-ins for the CRT string helpers. Usage: python3 t8_kf3run.py RESULT.pkl"""
import sys, struct, pickle, random, math, json, subprocess
from unicorn import *
from unicorn.x86_const import *
import pefile
RES = pickle.load(open(sys.argv[1], 'rb'))
EXE = '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe'
MAP = json.load(open('/tmp/kf3_map.json'))['funcs']
SY = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', '/tmp/kf3_repl.elf'], capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
def mk(maps):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    for base, data in maps:
        mu.mem_map(base, (len(data) + 0xFFFF) & ~0xFFFF); mu.mem_write(base, data)
    mu.mem_map(0x100000, 0x100000); mu.mem_map(0x2FFF0000, 0x1000); mu.mem_write(0x2FFF0000, b'\xf4')
    mu.mem_map(0x20000000, 0x10000)
    mu.mem_write(0x2000F000, struct.pack('<H', 0x027F)); mu.mem_write(0x2000F010, b'\xd9\x2d' + struct.pack('<I', 0x2000F000) + b'\xf4')
    mu.reg_write(UC_X86_REG_ESP, 0x180000); mu.emu_start(0x2000F010, 0x2000F016)      # x87 control word as the game sets it
    return mu
A = mk([(0x400000, pefile.PE(EXE.replace('dist/Heroes_MP_v1.5.1.exe', 'dist/Heroes_MP_v1.5.1.exe')).get_memory_mapped_image()[:0x700000]), (0x10000000, RES['dll'])])
Bm = mk([(0x400000, pefile.PE(EXE).get_memory_mapped_image())])
def call(mu, fn, args=(), xmm0=None, retxmm=False):
    sp = 0x180000
    for a in reversed(args): sp -= 4; mu.mem_write(sp, struct.pack('<I', a & 0xFFFFFFFF))
    sp -= 4; mu.mem_write(sp, struct.pack('<I', 0x2FFF0000)); mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_MXCSR, 0x1F80)
    if xmm0 is not None: mu.reg_write(UC_X86_REG_XMM0, xmm0)
    mu.emu_start(fn, 0x2FFF0000, count=100000)
    return mu.reg_read(UC_X86_REG_XMM0) & ((1 << 64) - 1) if retxmm else mu.reg_read(UC_X86_REG_EAX)
f2b = lambda f: struct.unpack('<I', struct.pack('<f', f))[0]
d2b = lambda d: struct.unpack('<Q', struct.pack('<d', d))[0]
random.seed(1); res = {}
# Scorpion: K2CastleArcherView::StartTurn's 2D normalise
bad = 0
for i in range(3000):
    v = [random.uniform(-100, 100), random.uniform(-100, 100)] if i % 10 else [random.uniform(-1e-3, 1e-3), 0.0]
    outs = []
    for mu, fn in ((A, 0x10003a90), (Bm, int(MAP['0x10003a90'][1], 16))):
        mu.mem_write(0x20000000, struct.pack('<2f', *v)); call(mu, fn, (0x20000000,)); outs.append(bytes(mu.mem_read(0x20000000, 8)))
    bad += outs[0] != outs[1]
res['scorpion normalise'] = bad
for nm, a in (('cos/sin #1', '0x1003c380'), ('cos/sin #2', '0x1003c540')):
    bad = 0
    for i in range(3000):
        x = (i % 48) * 0.2617994 if i < 1000 else random.uniform(-50, 50)
        x = struct.unpack('<d', struct.pack('<d', x))[0]
        ra = call(A, int(a, 16), xmm0=d2b(x), retxmm=True); rb = call(Bm, int(MAP[a][1], 16), xmm0=d2b(x), retxmm=True)
        bad += ra != rb
    res[nm] = bad
which = call(A, 0x1003c380, xmm0=d2b(1.0), retxmm=True)
# her CRT keeps the SSE2 path only while the x87 control word has all exceptions masked; else it uses x87 fcos/fsin, whose last
# bit can differ between processors. The moved copies always take the SSE2 path. Show the difference once:
A.mem_write(0x2000F000, struct.pack('<H', 0x037E)); A.reg_write(UC_X86_REG_ESP, 0x180000); A.emu_start(0x2000F010, 0x2000F016)
xx = 13.65527860363963
res['her cos, other x87 mode'] = 'differs from SSE2 path' if call(A, 0x1003c380, xmm0=d2b(xx), retxmm=True) != call(Bm, int(MAP['0x1003c380'][1], 16), xmm0=d2b(xx), retxmm=True) else 'same'
A.mem_write(0x2000F000, struct.pack('<H', 0x027F)); A.reg_write(UC_X86_REG_ESP, 0x180000); A.emu_start(0x2000F010, 0x2000F016)
res['#1 is'] = 'cos' if abs(struct.unpack('<d', struct.pack('<Q', which))[0] - math.cos(1.0)) < 1e-15 else 'sin'
bad = 0
for v in (0.0, -0.0, 1.5, float('inf'), float('-inf'), float('nan'), 1e-40, 3.4e38):
    for a, isd in (('0x1003c340', True), ('0x1003c360', False)):
        arg = list(struct.unpack('<2I', struct.pack('<d', v))) if isd else [f2b(v)]
        bad += (call(A, int(a, 16), arg) & 0xFFFF) != (call(Bm, int(MAP[a][1], 16), arg) & 0xFFFF)
res['float/double class'] = bad
# CRT stand-ins vs her CRT
def put(mu, a, s): mu.mem_write(a, s + b'\0')
bad = 0
for s in (b'C:\\Games\\KUF\\Save\\Slot01.sav', b'no_slash', b'a/b\\c/d', b''):
    for ch in (0x5c, 0x2f):
        r = []
        for mu, fn in ((A, 0x100247d0), (Bm, SY['k_strrchr'])):
            put(mu, 0x20000000, s); x = call(mu, fn, (0x20000000, ch)); r.append(0 if x == 0 else x - 0x20000000)
        bad += r[0] != r[1]
res['strrchr'] = bad
bad = 0
for d, src in ((b'abc', b'defgh'), (b'', b'x' * 20), (b'save', b'.tmp')):
    for fa, fb in ((0x10026ba0, 'k_strcpy_s'), (0x10026c30, 'k_strcat_s')):
        r = []
        for mu, fn in ((A, fa), (Bm, SY[fb])):
            mu.mem_write(0x20000000, b'\0' * 300); put(mu, 0x20000000, d); put(mu, 0x20000200, src)
            x = call(mu, fn, (0x20000000, 260, 0x20000200)); r.append((x, bytes(mu.mem_read(0x20000000, 64))))
        bad += r[0] != r[1]
res['strcpy_s / strcat_s'] = bad
bad = 0
for a_, b_ in ((b'Save', b'save'), (b'abc', b'abd'), (b'ABC', b'ab'), (b'', b''), (b'Zz', b'zZ')):
    r = []
    for mu, fn in ((A, 0x10026da0), (Bm, SY['k_stricmp'])):
        put(mu, 0x20000000, a_); put(mu, 0x20000100, b_); x = call(mu, fn, (0x20000000, 0x20000100)); x = x - (1 << 32) if x >= 1 << 31 else x
        r.append((x > 0) - (x < 0))
    bad += r[0] != r[1]
res['_stricmp (sign)'] = bad
bad = 0
for n in (0, 1, 15, 16, 17, 100, 300):
    r = []
    for mu, fn in ((A, 0x10024f90), (Bm, SY['k_memset'])):
        mu.mem_write(0x20000000, b'\x55' * 400); call(mu, fn, (0x20000004, 0xA7, n)); r.append(bytes(mu.mem_read(0x20000000, 400)))
    bad += r[0] != r[1]
res['memset'] = bad
for k, v in res.items(): print('%-22s %s' % (k, ('differences %d' % v) if isinstance(v, int) else v))
