"""t17 - TEST49 custom map versions. The built exe's real cm_scan / cm_find / cm_crc_of (lobby map checksum) and md_write (the
joiner writing the host's files) run on a virtual Data\\Mission\\Live folder (CRT fopen/fread/fclose and the Win32 file calls
stubbed). Before TEST49 a map's checksum was worked out once per game and cached by name, so:
  - a joiner with an older copy downloaded the host's files but still reported the old checksum (re-asked every 20 s, Start blocked);
  - a host who saved a new version with the game open kept advertising the old one.
Checks: the checksum follows every change of a file (download or edit) and equals an independent CRC of the three files; an
unchanged map is not read again; the replaced copy is kept as .old once per map (a retried download never replaces it); a file
the host does not have is removed; built-in maps follow edits too."""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
mu.mem_map(0, 0x1000)
B = 0x2F000000; mu.mem_map(B, 0x800000)
STUB, HEAPB = B, B + 0x100000
heap = [HEAPB]
LIVE = 'data\\mission\\live\\'
fs = {}; ver = {}; tick = [1000]; reads = []
def put(name, data): fs[LIVE + name.lower()] = bytes(data); ver[LIVE + name.lower()] = ver.get(LIVE + name.lower(), 0) + 1
def get(name): return fs.get(LIVE + name.lower())
handles = {}; nexth = [0x100]
NAMES = ['GetFileAttributesExA', 'MoveFileExA', 'DeleteFileA', 'CreateFileA', 'WriteFile', 'CloseHandle', 'GetTickCount', 'FindFirstFileA', 'FindNextFileA', 'FindClose']
SA = {n: STUB + 0x10 * i for i, n in enumerate(NAMES)}
mu.mem_write(STUB, b'\xf4' * 0x200)
for iat, n in ((0x988134, 'CreateFileA'), (0x988140, 'WriteFile'), (0x9881A4, 'GetTickCount'), (0x98814C, 'FindFirstFileA'), (0x988150, 'FindNextFileA'), (0x988148, 'FindClose')):
    w32(iat, SA[n])
w32(0x988170, STUB + 0x180); w32(0x98829C, STUB + 0x190)       # GetModuleHandleA, GetProcAddress
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, n=300): return bytes(mu.mem_read(a, n)).split(b'\0')[0].decode('latin1')
def fmt(f, ap):
    out = ''; i = 0
    while i < len(f):
        if f[i] != '%': out += f[i]; i += 1; continue
        j = i + 1
        while f[j] in '0123456789': j += 1
        c = f[j]; spec = f[i + 1:j]; v = r32(ap); ap += 4
        if c == 's': out += cstr(v)
        elif c == 'd': out += str(v - (1 << 32) if v >= 0x80000000 else v)
        elif c == 'x': out += ('%' + spec + 'x') % v
        i = j + 1
    return out
find = {}
def stubs(uc, a, size, u):
    if a == SA['GetFileAttributesExA']:
        p = cstr(arg(0)).lower()
        if p not in fs: ret(0, 12); return
        d = arg(2); mu.mem_write(d, bytes(36)); w32(d + 20, ver[p] * 7919 + 13); w32(d + 24, 0x01DA0000); w32(d + 28, 0); w32(d + 32, len(fs[p])); ret(1, 12)
    elif a == SA['MoveFileExA']:
        s_, d_ = cstr(arg(0)).lower(), cstr(arg(1)).lower()
        if s_ not in fs: ret(0, 12); return
        fs[d_] = fs.pop(s_); ver[d_] = ver.get(d_, 0) + 1; ver.pop(s_, None); ret(1, 12)
    elif a == SA['DeleteFileA']:
        p = cstr(arg(0)).lower(); ok = p in fs; fs.pop(p, None); ver.pop(p, None); ret(1 if ok else 0, 4)
    elif a == SA['CreateFileA']:
        h = nexth[0]; nexth[0] += 1; handles[h] = [cstr(arg(0)).lower(), bytearray()]; ret(h, 28)
    elif a == SA['WriteFile']:
        h = arg(0); handles[h][1] += bytes(mu.mem_read(arg(1), arg(2)))
        if arg(3): w32(arg(3), arg(2))
        ret(1, 20)
    elif a == SA['CloseHandle']:
        p, d = handles.pop(arg(0));
        if not p.endswith('netlog.txt'): fs[p] = bytes(d); ver[p] = ver.get(p, 0) + 1
        ret(1, 4)
    elif a == SA['GetTickCount']: tick[0] += 5000; ret(tick[0], 0)          # 5 s apart: cm_scan's 3 s throttle never hides a change
    elif a == SA['FindFirstFileA']:
        names = sorted(k[len(LIVE):] for k in fs if k.startswith(LIVE) and k.endswith('.stg'))
        find['l'] = names; find['i'] = 0
        if not names: ret(0xFFFFFFFF, 8); return
        fd = arg(1); mu.mem_write(fd, bytes(320)); mu.mem_write(fd + 44, names[0].encode() + b'\0'); find['i'] = 1; ret(0x55, 8)
    elif a == SA['FindNextFileA']:
        if find['i'] >= len(find['l']): ret(0, 8); return
        fd = arg(1); mu.mem_write(fd, bytes(320)); mu.mem_write(fd + 44, find['l'][find['i']].encode() + b'\0'); find['i'] += 1; ret(1, 8)
    elif a == SA['FindClose']: ret(1, 4)
    elif a == STUB + 0x180: ret(0x1234, 4)                                    # GetModuleHandleA
    elif a == STUB + 0x190: ret(SA.get(cstr(arg(1)), 0), 8)                    # GetProcAddress
mu.hook_add(UC_HOOK_CODE, stubs, begin=STUB, end=STUB + 0x1A0)
def hook(uc, a, size, u):
    if a == 0x4321A0: d, f = arg(0), arg(1); s_ = fmt(cstr(f), sp() + 12).encode() + b'\0'; mu.mem_write(d, s_); ret(len(s_) - 1, 0)
    elif a == 0x8D5E88: n = (arg(0) + 15) & ~15; p = heap[0]; heap[0] += n; mu.mem_write(p, bytes(n)); ret(p, 0)
    elif a == 0x920B8E:                                                         # fopen
        p = cstr(arg(0)).lower()
        if p not in fs: ret(0, 0); return
        h = nexth[0]; nexth[0] += 1; handles[h] = [p, 0]; reads.append(p); ret(h, 0)
    elif a == 0x91E4DB:                                                         # fread(buf, size, count, f)
        buf, sz, cnt, h = arg(0), arg(1), arg(2), arg(3); p, pos = handles[h]; d = fs[p][pos:pos + sz * cnt]
        mu.mem_write(buf, d); handles[h][1] += len(d); ret(len(d) // max(sz, 1), 0)
    elif a == 0x91D8BA: handles.pop(arg(0), None); ret(0, 0)                    # fclose
for x in (0x4321A0, 0x8D5E88, 0x920B8E, 0x91E4DB, 0x91D8BA): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
def run(fn, ecx=0, edx=0, args=()):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_ECX, ecx & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_EDX, edx & 0xFFFFFFFF)
    mu.reg_write(UC_X86_REG_EBP, 0); mu.emu_start(fn, RET, count=200000000)
    return mu.reg_read(UC_X86_REG_EAX)
SB = B + 0x200000
def s(txt): mu.mem_write(SB, txt.encode() + b'\0'); return SB
def crc(stem):                                                                  # independent model of cm_crc_stem
    c = 0xFFFFFFFF
    for e in ('.stg', '.map', '.nav'):
        d = get(stem + e)
        if d is None: c ^= 0x5A5A5A5A; continue
        for b in d:
            c ^= b
            for _ in range(8): c = (c >> 1) ^ (0xEDB88320 & (-(c & 1) & 0xFFFFFFFF))
    c = ~c & 0xFFFFFFFF
    return c or 1
def find_(stem, c): v = run(NM['cm_find'], s(stem), c); return v - (1 << 32) if v >= 0x80000000 else v
def crc_of(k): return run(NM['cm_crc_of'], k)
MD = None
def mdw(stem, ext, data):
    buf = B + 0x300000
    if data: mu.mem_write(buf, data)
    run(NM['md_write'], s(stem), ext, (buf, len(data)))
def md_new_download(stem):                                                      # what md_request does to the backup state
    m = r32(NM['md']); mu.mem_write(m + 36, stem.encode() + b'\0'); w32(m + 92, 0)
    if cstr(m + 100) != stem: mu.mem_write(m + 100, stem.encode() + b'\0'); w32(m + 96, 0)
bad = n = 0
def check(name, got, want):
    global bad, n
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
OLD = {'.stg': b'STG-v1' * 50, '.map': b'MAP-v1' * 4000, '.nav': b'NAV-v1' * 30, '.dds': b'DDS-v1' * 10}
NEW = {'.stg': b'STG-v2' * 55, '.map': b'MAP-v2' * 4000, '.dds': b'DDS-v2' * 10}         # the new version has no .nav
for e, d in OLD.items(): put('Camp_Ambush' + e, d)
put('Other.stg', b'x' * 100); put('Other.map', b'y' * 100)
old_crc = crc('Camp_Ambush')
for e, d in NEW.items(): put('Camp_Ambush_new' + e, d)        # only to work out the new checksum independently
new_crc = crc('Camp_Ambush_new')
for e in NEW: fs.pop(LIVE + 'camp_ambush_new' + e)
run(NM['md_init'])
# --- joiner with the older copy ---
check('old copy: does not match the host\'s new checksum', find_('Camp_Ambush', new_crc), -1)
check('old copy: matches its own checksum', find_('Camp_Ambush', old_crc), 27)
reads.clear(); find_('Camp_Ambush', old_crc)
check('unchanged map is not read again', [r for r in reads if 'camp' in r], [])
md_new_download('Camp_Ambush')
for ext, e in enumerate(('.stg', '.map', '.nav', '.dds')): mdw('Camp_Ambush', ext, NEW.get(e, b''))
check('download wrote the host\'s files', [get('Camp_Ambush' + e) for e in ('.stg', '.map', '.nav', '.dds')], [NEW['.stg'], NEW['.map'], None, NEW['.dds']])
check('old copy kept as .old files', [get('Camp_Ambush' + e + '.old') for e in ('.stg', '.map', '.nav', '.dds')], [OLD['.stg'], OLD['.map'], OLD['.nav'], OLD['.dds']])
check('  "old copy kept" flag for the chat line', r32(r32(NM['md']) + 92), 1)
check('THE FIX: after the download the joiner matches the host', find_('Camp_Ambush', new_crc), 27)
check('  checksum = independent CRC of the new files', crc_of(0) if r32(NM['cm_n']) and cstr(r32(NM['cm'])).lower() == 'camp_ambush' else None, new_crc)
check('.old files are not listed as maps', [cstr(r32(NM['cm']) + 88 * k).lower() for k in range(r32(NM['cm_n']))], ['camp_ambush', 'other'])   # Windows names are case-blind; the stub lists lower case
# --- a retried download in the same game does not replace the first .old ---
md_new_download('Camp_Ambush')
mdw('Camp_Ambush', 0, b'STG-v3' * 10)
check('retry: .old still the author\'s original', get('Camp_Ambush.stg.old'), OLD['.stg'])
check('retry: new file written', get('Camp_Ambush.stg'), b'STG-v3' * 10)
put('Camp_Ambush.nav', b'stale')                                               # a .nav reappears; the host still has none
mdw('Camp_Ambush', 2, b'')
check('retry: a file the host does not have is removed', get('Camp_Ambush.nav'), None)
# --- host edits the map with the game open ---
put('Other.map', b'z' * 120)
check('host edit: checksum follows the saved file', crc_of(1), crc('Other'))
put('Other.nav', b'n' * 10)
check('host edit: a new .nav counts', crc_of(1), crc('Other'))
# --- built-in map edited ---
put('4_Colonock.stg', b'b' * 64); put('4_Colonock.map', b'c' * 64)
check('built-in map checksum', crc_of(-1), crc('4_Colonock'))
put('4_Colonock.map', b'd' * 64)
check('built-in map edited: follows', crc_of(-1), crc('4_Colonock'))
print('map versions: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
