"""Test 41: crus_restore (net/eq.c) run in the built exe on every Crusaders co-op stage the Crusaders installer ships.
usage: t11_crusfix.py CRUSADERS_INSTALLER.bat CRUSADERS_MISSION_DIR
Checks: the 3 placements in net/crusfix_tab.h become the Crusaders mission's own record again (every byte but the level +0x5B);
every other byte of every stage is untouched; stages not in the table are untouched; a second run changes nothing; a plain
(un-baked) conversion is untouched; the wrong map index (another mission) changes nothing."""
import sys, re, base64, gzip, struct, json, hashlib, glob, os, subprocess
sys.argv, args = sys.argv[:1], sys.argv[1:]
from emu import *
ROOT = '/home/claude/battle-for-bersia-mp'
sys.path.insert(0, ROOT + '/crusconv'); import convert
SYM = {}
for l in subprocess.run(['llvm-nm', ROOT + '/net/net.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3: SYM[p[2]] = int(p[0], 16)
STUB = 0x2FFD0000; mu.mem_map(STUB, 0x1000); mu.mem_write(STUB, b'\xb8\xff\xff\xff\xff\xc2\x1c\x00')
w32(0x988134, STUB)                                                   # netlog: CreateFileA fails -> ls_log writes nothing
coopf = []; a = SYM['coopf']
while True:
    p = r32(a)
    try: s = bytes(mu.mem_read(p, 12)).split(b'\0')[0] if p else b''
    except Exception: s = b''
    if not s or not re.match(rb'^[A-Z0-9_]+$', s): break
    coopf.append(s.decode()); a += 4
bat, cdir = args
s = open(bat, 'rb').read().decode('latin1')
pk = gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]', '', s[s.index('#PAYLOAD') + 9:])))
jl = struct.unpack_from('<I', pk, 0)[0]; man = json.loads(pk[4:4 + jl]); blob = pk[4 + jl:]
srcs = {hashlib.sha256(open(p, 'rb').read()).hexdigest(): p for p in glob.glob(os.path.join(cdir, '*.stg'))}
BUF = 0x31000000; mu.mem_map(BUF, 0x80000)
def run(data, name):
    mu.mem_write(BUF, bytes(0x80000)); mu.mem_write(BUF, data)
    cnt = struct.unpack_from('<I', data, 584)[0]
    eax, pops, saved = call(SYM['crus_restore'], [BUF, 100 + coopf.index(name), cnt])
    assert pops == 0 and saved, name
    return eax, bytes(mu.mem_read(BUF, len(data)))
def recs(b): n = struct.unpack_from('<I', b, 584)[0]; return [b[588 + i * 548:588 + (i + 1) * 548] for i in range(n)]
TABLE = {('V2110', 1), ('V2170', 2), ('X3116', 9)}        # test 42 (USER): the Regnier 13 / Kendal 16, 17 / Gerald 9 changes stay
bad = 0; nst = 0; fixed = set()
for m in man:
    o = m['out']
    if not o.lower().endswith('.stg') or '\\mission\\' not in o.lower() or m['op'] != 'delta': continue
    name = o.split('\\')[-1][:-4]
    if name not in coopf: continue
    src = open(srcs[m['sha']], 'rb').read()
    d = blob[m['off']:m['off'] + m['len']]; r = bytearray(); p = 0
    while p < len(d):
        if d[p:p + 1] == b'C': a_, n = struct.unpack_from('<II', d, p + 1); r += src[a_:a_ + n]; p += 9
        else: n = struct.unpack_from('<I', d, p + 1)[0]; r += d[p + 5:p + 5 + n]; p += 5 + n
    shipped = bytes(r); conv = convert.convert_stg(src, lambda k, v: v, lambda u: 10000 + u, [])[0]
    nst += 1
    done, out = run(shipped, name)
    hdr = 588
    if out[:hdr] != shipped[:hdr] or out[hdr + len(recs(shipped)) * 548:] != shipped[hdr + len(recs(shipped)) * 548:]:
        print('FAIL outside the troop list', name); bad += 1
    want = sum(1 for (n_, i) in TABLE if n_ == name)
    if done != want: print('FAIL count', name, done, want); bad += 1
    for i, (x, y) in enumerate(zip(recs(shipped), recs(out))):
        if (name, i) in TABLE:
            c = recs(conv)[i]
            diff = [q for q in range(548) if y[q] != c[q] and q != 0x5b]
            if diff or y[0x5b] != x[0x5b]: print('FAIL restore', name, i, [hex(q) for q in diff]); bad += 1
            else: fixed.add((name, i))
        elif x != y: print('FAIL touched', name, i); bad += 1
    done2, out2 = run(out, name)                         # second run: nothing left to do
    if done2 or out2 != out: print('FAIL second run', name); bad += 1
    if len(recs(conv)) == len(recs(shipped)):            # a plain conversion has nothing baked
        done3, out3 = run(conv, name)
        if done3 or out3 != conv: print('FAIL plain conversion touched', name); bad += 1
    other = 'V2000' if name != 'V2000' else 'V2020'      # the same file under another mission's index: untouched
    eax, _ = call(SYM['crus_restore'], [BUF, 100 + coopf.index(other), 0])[0], 0
    done4, out4 = run(shipped, other)
    if (done4 or out4 != shipped) and (other, 1) not in TABLE: print('FAIL other index', name); bad += 1
print('stages', nst, 'restored', len(fixed), 'of', len(TABLE), 'problems', bad)
sys.exit(1 if bad or fixed != TABLE else 0)
