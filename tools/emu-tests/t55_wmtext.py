"""t55 - the Troop / Hero Battle crash (USER 2026-12-20 10:55: "the game is crashing with no dump or log generated the moment they click
troop battle or hero battle"; Nokinsu's page-heap dump 11:44: fread at 0x7A8D75 in WorldMap_TroopInfo's loader FUN_007a8af0 ran past
the table's heap block). Those menus reload the tables; the loader reads each language row's two texts into FIXED fields of a
0x140-byte record (name 0x40 at +0, description 0x100 at +0x40) and puts a 0 after the stored length - 64g's Scorpion Catapult
description was 258 characters. The built exe's real sox_fopen on the game's Worldmap_TroopInfo_ENG.sox:
  - every row (the game's and ours) fits: name <= 63, description <= 255 characters (the field less its 0);
  - the Scorpion Catapult's row is there, with its whole (shortened) description;
  - put_strn clamps: a 300-character description written through the 'M' path comes out as 255.
usage: t55_wmtext.py [SOX_DIR]"""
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
w = table('ENG\\Worldmap_TroopInfo_ENG.sox')
cnt = struct.unpack_from('<i', w, 4)[0]; p = 8; rows = []
for i in range(cnt):
    rid = struct.unpack_from('<i', w, p)[0]; a, p = sstr(w, p + 4); b, p = sstr(w, p); rows.append((rid, a, b))
check('rows: the game\'s 56 + the new jobs', cnt >= 56 + 19, True)
check('every name fits its 0x40 field', [r[:2] for r in rows if len(r[1]) > 63], [])
check('every description fits its 0x100 field', [(r[0], len(r[2])) for r in rows if len(r[2]) > 255], [])
sc = [r for r in rows if r[0] == 74]
check('Scorpion Catapult row present', len(sc), 1)
if sc:
    check('its name', sc[0][1], 'Scorpion Catapult')
    check('its description whole (ends with the last sentence)', sc[0][2].endswith('fire and ice hurt it badly.'), True)
    check('its description length (<= 255)', len(sc[0][2]) <= 255, True)
# put_strn itself: 300 characters -> 255
buf = HEAP[0]; HEAP[0] += 0x400; s300 = HEAP[0]; HEAP[0] += 0x200; mu.mem_write(s300, b'x' * 300 + b'\0')
if 'put_strn' in NM:
    end = run(NM['put_strn'], (buf, s300, 0xFF))
    check('put_strn: length field 255', struct.unpack('<h', bytes(mu.mem_read(buf, 2)))[0], 255)
    check('put_strn: returns past the 255 characters', end - buf, 257)
print('%d checks, %d problems' % (n, bad))
