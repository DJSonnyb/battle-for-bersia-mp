"""Crusaders installer + the Crusaders campaigns for Co-op Story (USER 2026-12-07, Gerald first; Test 59, USER 2026-12-18:
"add the additional files needed for the crusaders world maps to the installer so that all crusaders campaigns can be tested").

usage: crus_campaign_installer.py [BASE_PAYLOAD]
Starts from the current Crusaders installer payload (default dist/crus_payload.bin, as written by crus_installer.py +
crus_extras.py - co-op missions and the voices part; Co-op Story 46 used crusbase/crus_payload_v92.bin) and adds the campaign
files made by crusconv/campaign.py (H V E X: world maps, castles, place names, briefings, pub text, world-map / briefing voice)
and the campaign-only missions made by crusconv/convert.py (endings H0200 V2200 E1140 X3140, Regnier's world-map mission X3008)
from cruscamp/ - all in the "missions" part. As crus_installer.py, no Crusaders file is stored: each file is 'copy file X
from your Crusaders install' or a copy/insert delta, all SHA-256 checked. A file already in the payload must be identical
(skipped), so running it twice changes nothing. Then run scripts/crus_bat.py to write the .bat.
KUF_CRUS_DATA = the extracted Crusaders data (see BUILD.md)."""
import os as _os_; ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__))) + '/'
import os, sys, json, gzip, struct, hashlib
sys.path.insert(0, ROOT + 'scripts')
K = ROOT
CRUS = (os.environ.get('KUF_CRUS_DATA') or exit('set KUF_CRUS_DATA (see BUILD.md)')) + '/'
CAMP = K + 'cruscamp/'
def sha(b): return hashlib.sha256(b).hexdigest()

BASE = sys.argv[1] if len(sys.argv) > 1 else K + 'dist/crus_payload.bin'
base = gzip.decompress(open(BASE, 'rb').read())
jl = struct.unpack_from('<I', base, 0)[0]
man = json.loads(base[4:4 + jl]); blob = bytearray(base[4 + jl:])
have = {m['out'].lower(): m for m in man}
n0 = len(man)

# Crusaders source files by sha (any folder) and by (folder, name)
src = {}; byname = {}
for dp, dn, fn in os.walk(CRUS):
    for f in fn:
        p = os.path.join(dp, f); b = open(p, 'rb').read(); h = sha(b)
        src.setdefault(h, (f, len(b)))
        byname.setdefault((os.path.basename(dp).lower(), f.lower()), (p, f, len(b), h))

# derived (converted) campaign file -> its Crusaders original: (folder, name)
CH = {7: 'H', 8: 'V', 9: 'E', 10: 'X'}; BL = {'H': 'HN', 'V': 'VL', 'E': 'EL', 'X': 'HT'}
def origin(rel):
    nm = rel.split('\\')[-1]; low = rel.lower()
    if '\\worldmap\\worldmapfield_' in low: return ('worldmap', 'WorldmapField_%s.stg' % CH[int(nm[14:-4])])
    if '\\worldmap\\worldmapcastle' in low: return ('worldmap', 'WorldmapCastle%s_%s.stg' % (nm[14:18], CH[int(nm[19:-4])]))
    if low.startswith('data\\map\\wmblockinfo_'): return ('map', 'WMBLOCKINFO_%s.DAT' % BL[CH[int(nm[12:-4])]])
    if '\\mission\\briefing\\' in low: return ('briefing', nm)
    if low.startswith('data\\mission\\') and low.endswith('.stg'): return ('mission', nm)
    if low.startswith('data\\text\\eng\\usertexttable'): return ('eng', 'UserTextTable%04d_ENG.txt' % int(nm[13:-8]))
    raise SystemExit('no source rule for ' + rel)

sys.path.insert(0, K + 'scripts')
from crus_installer_delta import delta
added = 0; same = 0
for dp, dn, fn in os.walk(CAMP):
    for f in sorted(fn):
        p = os.path.join(dp, f); rel = os.path.relpath(p, CAMP).replace('/', '\\')
        b = open(p, 'rb').read(); h = sha(b)
        if rel.lower() in have:
            if have[rel.lower()]['osha'] != h: raise SystemExit('different file already in the installer: ' + rel)
            same += 1; continue
        if h in src:
            s = src[h]; man.append(dict(out=rel, src=s[0], dir='', size=s[1], sha=h, op='copy', osha=h))
        else:
            fold, nm = origin(rel)
            sp, sname, ssize, sh = byname[(fold, nm.lower())]
            d = delta(open(sp, 'rb').read(), b)
            man.append(dict(out=rel, src=sname, dir='', size=ssize, sha=sh, op='delta', off=len(blob), len=len(d), osha=h, osize=len(b)))
            blob += d
        have[rel.lower()] = man[-1]; added += 1
js = json.dumps(man, separators=(',', ':')).encode()
pk = gzip.compress(struct.pack('<I', len(js)) + js + bytes(blob), 9, mtime=0)
print('base files', n0, '+ campaign files', added, '(already there:', same, ') =', len(man), 'deltas', sum(m['op'] == 'delta' for m in man), 'packed', len(pk))
open(K + 'dist/crus_payload.bin', 'wb').write(pk)
