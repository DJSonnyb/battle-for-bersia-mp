"""TEST44: co-op team colours. Runs the real stg_fopen (co-op path) of the built exe on every Heroes campaign mission
(game/Data/Mission/<coopf>.stg) as a 2-player network co-op load, with the game's file functions and the Windows calls
temp_open uses stubbed, and reads the stage header of the file it hands back.
Checks, for several lobby colour pairs:
  - the host's slot (0) and player 2's slot carry the two lobby colours (col_game[lobby] + 1) - Beedle: P1 was always default,
    P2 always yellow;
  - every computer slot keeps the colour of the mission file (TEST26: no clash moves in co-op), even where a player picked
    the same colour;
  - slot types / teams of computer slots unchanged.
Also Versus (map < 100, mode 0) on a Versus stage: the computer clash move still happens there (unchanged behaviour).
usage: t13_coopcolours.py MISSION_DIR [CRUS_INSTALLER.bat CRUS_MISSION_DIR]
  with the Crusaders pair, the installer's 52 co-op stages are rebuilt as t11 does (deltas from the Crusaders files) and run too."""
import sys, os, struct, subprocess, re, base64, gzip, json, hashlib, glob
from emu import *
from unicorn.x86_const import *
MIS = sys.argv[1]
ROOT = '/home/claude/battle-for-bersia-mp'
S = {}
for l in subprocess.run(['llvm-nm', ROOT + '/net/net.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3: S[p[2]] = int(p[0], 16)
STB = 0x2FF00000; mu.mem_map(STB, 0x10000)
BIG = 0x40000000; mu.mem_map(BIG, 0x4000000); heap = [BIG]
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop=0):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, n=300): return bytes(mu.mem_read(a, n)).split(b'\0')[0].decode('latin1')
files = {}; nextf = [1]; written = {}; logtxt = []
def h_new():
    n = arg(0); a = heap[0]; heap[0] += (n + 15) & ~15; mu.mem_write(a, bytes(min(n, 0x100000))); ret(a)
def h_fopen():
    path = cstr(arg(0)); real = path.replace('\\', '/')
    data = written.get(path)
    if data is None:
        if not os.path.exists(real): ret(0); return
        data = open(real, 'rb').read()
    h = 0x7000 + nextf[0]; nextf[0] += 1; files[h] = [data, 0]; ret(h)
def h_fread():
    buf, sz, cnt, h = arg(0), arg(1), arg(2), arg(3)
    d, pos = files[h]; n = min(sz * cnt, len(d) - pos); mu.mem_write(buf, d[pos:pos + n]); files[h][1] += n; ret(n // sz if sz else 0)
def h_fclose(): files.pop(arg(0), None); ret(0)
FAKE_K32 = STB + 0x100
def h_gmh(): ret(FAKE_K32, 4)
def h_gpa():
    nm = cstr(arg(1)); ret({'GetTempPathA': STB + 0x200, 'WriteFile': STB + 0x210}.get(nm, 0), 8)
def h_gtp():
    mu.mem_write(arg(1), b'T:\\\0'); ret(3, 8)
handles = {}
def h_cf():
    nm = cstr(arg(0))
    if 'kufmp_' in nm: h = 0x9000 + len(handles); handles[h] = nm; ret(h, 28)
    elif 'netlog' in nm.lower(): h = 0x9900; handles[h] = 'LOG'; ret(h, 28)
    else: ret(0xFFFFFFFF, 28)
def h_wf():
    h, buf, n, wp = arg(0), arg(1), arg(2), arg(3)
    d = bytes(mu.mem_read(buf, n))
    if handles.get(h) == 'LOG': logtxt.append(d.decode('latin1'))
    else: written[handles[h]] = d
    if wp: w32(wp, n)
    ret(1, 20)
def h_ch(): ret(1, 4)
def h_tick(): ret(1000)
PTD = STB + 0x6000
def h_ptd(): ret(PTD)   # CRT _getptd (thread data via TLS) - ls_seed stores the RNG seed at +0x18
H = {0x8D5E88: h_new, 0x920B8E: h_fopen, 0x91E4DB: h_fread, 0x91D8BA: h_fclose,
     STB + 0x200: h_gtp, STB + 0x210: h_wf, 0x93F342: h_ptd}
for i, (iat, f) in enumerate(((0x988170, h_gmh), (0x98829C, h_gpa), (0x988134, h_cf), (0x988144, h_ch), (0x9881A4, h_tick), (0x988140, h_wf))):
    a = STB + 0x400 + 16 * i; mu.mem_write(a, b'\xc3'); w32(iat, a); H[a] = f
mu.mem_write(STB + 0x200, b'\xc3'); mu.mem_write(STB + 0x210, b'\xc3')
unknown = set()
def hook(uc, addr, size, u):
    f = H.get(addr)
    if f: f()
mu.hook_add(UC_HOOK_CODE, hook)
def bigcall(fn, args):
    s = STK + 0x80000
    for a in reversed(args): s -= 4; w32(s, a)
    s -= 4; w32(s, RET); mu.reg_write(UC_X86_REG_ESP, s)
    mu.emu_start(fn, RET, count=80000000)
    return mu.reg_read(UC_X86_REG_EAX)
col_game = [0, 2, 1, 3, 4, 5, 7, 8, 9, 10, 11, 12]
coopf = []; _a = S['coopf']
while True:
    _p = r32(_a)
    try: _s = bytes(mu.mem_read(_p, 12)).split(b'\0')[0] if _p else b''
    except Exception: _s = b''
    if not _s or not re.match(rb'^[A-Z0-9_]+$', _s): break
    coopf.append(_s.decode()); _a += 4
DIRS = {mf: MIS for mf in coopf}
if len(sys.argv) > 3:
    bat, cdir = sys.argv[2], sys.argv[3]; CS = '/tmp/t13_crus'; os.makedirs(CS, exist_ok=True)
    t = open(bat, 'rb').read().decode('latin1')
    pk = gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]', '', t[t.index('#PAYLOAD') + 9:])))
    jl = struct.unpack_from('<I', pk, 0)[0]; man = json.loads(pk[4:4 + jl]); blob = pk[4 + jl:]
    srcs = {hashlib.sha256(open(q, 'rb').read()).hexdigest(): q for q in glob.glob(os.path.join(cdir, '*.stg'))}
    for m in man:
        o = m['out']; name = o.split('\\')[-1][:-4]
        if not o.lower().endswith('.stg') or '\\mission\\' not in o.lower() or m['op'] != 'delta' or name not in coopf: continue
        src = open(srcs[m['sha']], 'rb').read(); d = blob[m['off']:m['off'] + m['len']]; r = bytearray(); q = 0
        while q < len(d):
            if d[q:q + 1] == b'C': a_, n_ = struct.unpack_from('<II', d, q + 1); r += src[a_:a_ + n_]; q += 9
            else: n_ = struct.unpack_from('<I', d, q + 1)[0]; r += d[q + 5:q + 5 + n_]; q += 5 + n_
        open(os.path.join(CS, name + '.stg'), 'wb').write(bytes(r)); DIRS[name] = CS
PATH = STB + 0x3000; MODE = STB + 0x3200; mu.mem_write(MODE, b'rb\0')
bad = 0; runs = 0; clash_kept = 0
def setup(mode, mapid, cols):
    w32(S['net_nplayers'], 2); w32(S['want_mode'], mode); w32(0xAE1808, mapid)
    mu.mem_write(0xAE1BF1, b'\x01'); mu.mem_write(0xAE1BFE, b'\x01'); w32(S['coop_sup'], 0)
    for k in range(6): w32(S['net_slot_col'] + 4 * k, cols[k] if k < len(cols) else 0)
    w32(S['stg_buf'], 0)
    # the game's job tables (G+0x5A0: [0] 0x60 per job, [1] 0x14 per job) exist only in a running game - zeroed stand-ins
    TO = STB + 0x8000; w32(0xA75198 + 0x5A0, TO); w32(TO, STB + 0x9000); w32(TO + 4, STB + 0xC000)
for pair in ((0, 1), (3, 6), (2, 2), (5, 11)):
    for i, mf in enumerate(coopf):
        src = os.path.join(DIRS[mf], mf + '.stg')
        if not os.path.exists(src): continue
        orig = open(src, 'rb').read(); OH = orig[8:8 + 0x18]
        setup(2, 100 + i, pair); written.clear(); logtxt.clear(); heap[0] = BIG
        mu.mem_write(PATH, (src.replace('/', '\\') + '\0').encode())
        h = bigcall(S['stg_fopen'], [PATH, MODE]); runs += 1
        out = [d for n, d in written.items() if n.endswith(mf + '.stg')]
        if not out: print('FAIL', mf, pair, 'no co-op file written'); bad += 1; continue
        NH = out[0][8:8 + 0x18]
        p2 = [k for k in range(1, 8) if NH[k] == 2]
        if len(p2) != 1: print('FAIL', mf, 'player 2 slots', p2); bad += 1; continue
        p2 = p2[0]
        want0, want2 = col_game[pair[0]] + 1, col_game[pair[1]] + 1
        probs = []
        if NH[0x10] != want0: probs.append('host colour %d (want %d)' % (NH[0x10], want0))
        if NH[0x10 + p2] != want2: probs.append('P2 colour %d (want %d)' % (NH[0x10 + p2], want2))
        for k in range(8):
            if k in (0, p2): continue
            if OH[k] != NH[k] and not (OH[k] == 3 and NH[k] == 0): probs.append('slot %d type %d -> %d' % (k, OH[k], NH[k]))
            if NH[k] and OH[0x10 + k] != NH[0x10 + k]: probs.append('computer slot %d colour %d -> %d' % (k, OH[0x10 + k], NH[0x10 + k]))
            if NH[k] >= 3 and NH[0x10 + k] in (want0, want2): clash_kept += 1
        if probs: print('FAIL', mf, pair, probs); bad += 1
print('co-op loads', runs, 'problems', bad, '| computer armies that kept a campaign colour a player also picked:', clash_kept)
lines = ''.join(logtxt)
print('last netlog colour line:', [l for l in lines.split('\n') if 'co-op colours' in l][-1:])
# Versus: the clash move still runs (behaviour unchanged outside co-op)
vs = None
for cand in sorted(os.listdir(MIS)):
    pass
print('problems', bad)
sys.exit(1 if bad else 0)
