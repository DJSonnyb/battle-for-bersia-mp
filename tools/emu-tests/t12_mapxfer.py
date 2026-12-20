"""Test 43: custom map download (net.c md_*) run in the built exe on a real Map Forge 1000x1000 map (5.0 MB .map) and a
255-troop stage. Host: md_load / md_host_tick send every file in 'KF' pieces (p2p_send captured); joiner: md_recv on those
pieces, md_write captured. Checks every file arrives whole and identical, and a file over the limit is refused (not cut off).
usage: t12_mapxfer.py DIR_WITH_Big1000.{stg,map,nav,dds}"""
import sys, os, struct, subprocess
d = sys.argv[1]; sys.argv = sys.argv[:1]
from emu import *
from unicorn.x86_const import *
ROOT = '/home/claude/battle-for-bersia-mp'
S = {}
for l in subprocess.run(['llvm-nm', ROOT + '/net/net.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3: S[p[2]] = int(p[0], 16)
BIG = 0x40000000; mu.mem_map(BIG, 64 << 20); heap = [BIG]
STB = 0x2FF00000; mu.mem_map(STB, 0x10000)
def stub(i, code): a = STB + i * 16; mu.mem_write(a, code); return a
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop=0):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
files = {}; handles = {}; sent = []; written = {}; clock = [1000]
def cstr(a): return bytes(mu.mem_read(a, 128)).split(b'\0')[0].decode('latin1')
def h_new():  n = arg(0); a = heap[0]; heap[0] = (a + n + 15) & ~15; ret(a)
def h_fopen():
    p = cstr(arg(0)).replace('\\', '/').split('/')[-1]
    if p in files: k = len(handles) + 1; handles[k] = [files[p], 0]; ret(k)
    else: ret(0)
def h_fread():
    buf, sz, n, f = arg(0), arg(1), arg(2), arg(3); dta, pos = handles[f]; c = dta[pos:pos + sz * n]
    if c: mu.mem_write(buf, c)
    handles[f][1] += len(c); ret(len(c) // sz)
def h_fclose(): ret(0)
def h_tick(): clock[0] += 16; ret(clock[0])
def h_send():   # thiscall p2p_send(this, u64 to, d, n, type, chan) - callee pops 24
    dd, n = arg(2), arg(3); sent.append(bytes(mu.mem_read(dd, n))); ret(1, 24)
def h_owner():  # thiscall (this, u64 *r, u64 id) - pops 12
    w32(arg(0), 77); w32(arg(0) + 4, 0); ret(arg(0), 12)
def h_write():  # md_write(stem, ext, d, n): internal (fastcc) - stem ECX, ext EDX, d / n on the stack
    ext, dd, n = mu.reg_read(UC_X86_REG_EDX), arg(0), arg(1); written[ext] = bytes(mu.mem_read(dd, n)) if n > 0 else b''; ret(0)
def h_noop(): ret(0)
H = {0x8D5E88: h_new, 0x920B8E: h_fopen, 0x91E4DB: h_fread, 0x91D8BA: h_fclose, S['md_write']: h_write, S['chat_add']: h_noop}
tick = stub(0, b'\xc3'); w32(0x9881A4, tick); H[tick] = h_tick
w32(0x988134, stub(1, b'\xb8\xff\xff\xff\xff\xc2\x1c\x00'))           # netlog CreateFileA fails -> ls_log writes nothing
sendf = stub(2, b'\xc3'); ownf = stub(3, b'\xc3'); H[sendf] = h_send; H[ownf] = h_owner
vt = STB + 0x1000; w32(vt + 0, sendf); w32(vt + 35 * 4, ownf)
obj = STB + 0x2000; w32(obj, vt)
ctx = STB + 0x3000
for i in range(10): w32(ctx + 4 * i, obj)
w32(S['ctx'], ctx)
def hook(uc, addr, size, u):
    f = H.get(addr)
    if f: f()
mu.hook_add(UC_HOOK_CODE, hook)
MD = None
def run(stemname):
    global MD
    sent.clear(); written.clear()
    w32(S['net_is_host'], 1); call(S['md_init'], [])
    MD = r32(S['md'])
    for off in (12, 16, 20, 24): w32(MD + off, 0)
    w32(MD + 12, 0xFFFFFFFF); w32(MD + 24, 1)                                # ext -1, busy
    mu.mem_write(MD + 36, stemname.encode() + b'\0')
    for _ in range(100000):
        call(S['md_host_tick'], [])
        if r32(MD + 24) == 0: break
    # joiner
    w32(S['net_is_host'], 0); w32(S['lobby'], 1); w32(S['lobby'] + 4, 0)
    w32(MD + 68, 0xFFFFFFFF); w32(MD + 72, 0); w32(MD + 76, 0); w32(MD + 80, 1)   # rext, rgot, rtot, active
    PK = 0x48000000
    for pk in sent:
        mu.mem_write(PK, pk); mu.reg_write(UC_X86_REG_EDX, 0); call(S['md_recv'], [PK, len(pk)], ecx=77)   # internal call: from in ECX:EDX, b / got on the stack (as net_update calls it)
    return list(sent), dict(written)
mu.mem_map(0x48000000, 0x10000)
ext = ['.stg', '.map', '.nav', '.dds']
for e in ext: files['Big1000' + e] = open(os.path.join(d, 'Big1000' + e), 'rb').read()
pk, wr = run('Big1000')
ok = all(wr.get(i) == files['Big1000' + ext[i]] for i in range(4))
print('1000x1000 map: %d pieces sent, files arrived whole and identical: %s (sizes %s)' % (len(pk), ok, [len(wr.get(i, b'')) for i in range(4)]))
# over the limit: a 7 MB .map is refused (joiner told there is none), never cut off
files['Huge.stg'] = files['Big1000.stg']; files['Huge.map'] = bytes(7 << 20); files['Huge.nav'] = files['Big1000.nav']; files['Huge.dds'] = files['Big1000.dds']
pk2, wr2 = run('Huge')
refused = wr2.get(1) == b'' and wr2.get(0) == files['Huge.stg']
print('7 MB .map: refused, not cut off: %s (map written %d bytes)' % (refused, len(wr2.get(1, b'x'))))
sys.exit(0 if ok and refused else 1)
