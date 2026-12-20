"""Add the extra (non-mission) files to the Crusaders installer's payload: dist/crus_payload.bin for scripts/crus_bat.py.

usage: crus_extras.py BASE_CRUSADERS_INSTALLER.bat
  BASE ... .bat : the last published Crusaders installer (its manifest + deltas are kept exactly; crus_installer.py rebuilds
                  them from crusout3 / crusmus when those are at hand - then pass that build's .bat here)
  $KUF_CRUS_DATA/SysVoice/ENG : Crusaders' S_HIR_PL / S_ECL_PL / S_HEX_PL / S_VEL_PL.xsb + W_HU_Cmd / W_DU_Cmd.xwb (Steam English)
  $KUF_GAME/Data/SysVoice/ENG : Heroes' S_PLR_<HERO>.xsb + W_PLR_<Hero>.xwb for Gerald, Kendal, Regnier, Lucretia (Steam English)
  A base that already carries extras (e.g. the published Test 45+ installer) has them taken off first, then all are added again.

v1.5.1 test 45 (USER 2026-12-09: Gerald's troop voice lines "purely use the crusaders Voice lines"; 2026-12-10: "add everything to
test 45 ... to restore the originals they would just verify files on steam"):
  Data\\SysVoice\\ENG\\W_PLR_Gerald.xwb <- delta from the player's Crusaders W_HU_Cmd.xwb (tools/voice/gerald_commands.py logic:
  his 14 Heroes command waves swapped for the Crusaders takes of the same cues). Only the Heroes bank header / tables are
  literals - no audio is shipped. It REPLACES a Heroes file, so the entry carries 'bak': the installer keeps the original as
  W_PLR_Gerald_original.xwb and its uninstall puts it back (never deletes it).
Test 58 (USER 2026-12-17 15:32: "the same we did for Geralds combat lines ... for the other crusaders characters in heroes - so
porting the combat/troop lines for Lucretia, Kendal and Regnier"): the same for Kendal (Crusaders S_ECL_PL, W_HU_Cmd), Regnier
(S_HEX_PL, W_DU_Cmd) and Lucretia (S_VEL_PL, W_DU_Cmd) - the pairs found from the report bank each Heroes list uses (W_ECL / W_HEX
/ W_VEL_Report, same cue -> report wave numbers as the Crusaders list). Only the 14 command waves of each; the report / spell
lines are the reporter banks' (unchanged); Lucretia's 7 "__player_sound" waves (a cue the game never plays) become silent
1-sample entries so that no Heroes audio is shipped."""
import os as _os_; ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__))) + '/'
import sys, re, base64, gzip, struct, json, hashlib
sys.path.insert(0, ROOT + 'tools/voice')
from extract_lines import xsb_cues
from replace_waves import raw_entry, swap_entries
sha = lambda b: hashlib.sha256(b).hexdigest()
base = sys.argv[1]
C = (_os_.environ.get('KUF_CRUS_DATA') or exit('set KUF_CRUS_DATA')) + '/SysVoice/ENG/'
H = (_os_.environ.get('KUF_GAME') or exit('set KUF_GAME')) + '/Data/SysVoice/ENG/'

def delta(s, t):
    """copy runs from s (8-byte gram index) + literals; self-checked (same op format as crus_installer.py)"""
    G = 8; idx = {}
    for i in range(0, len(s) - G + 1):
        l = idx.setdefault(s[i:i + G], [])
        if len(l) < 8: l.append(i)
    out = bytearray(); lit = bytearray(); i = 0; exp = 0
    def flush():
        nonlocal lit
        if lit: out.extend(b'L' + struct.pack('<I', len(lit)) + lit); lit = bytearray()
    while i < len(t):
        best = None; bl = 0
        cands = ([exp] if s[exp:exp + G] == t[i:i + G] and len(t[i:i + G]) == G else []) + idx.get(t[i:i + G], [])
        for c in cands:
            n = 0
            while i + n < len(t) and c + n < len(s) and t[i + n] == s[c + n]: n += 1
            if n > bl: bl, best = n, c
        if bl >= 16: flush(); out.extend(b'C' + struct.pack('<II', best, bl)); i += bl; exp = best + bl
        else: lit.append(t[i]); i += 1; exp += 1
    flush()
    r = bytearray(); p = 0
    while p < len(out):
        if out[p:p + 1] == b'C': a, n = struct.unpack_from('<II', out, p + 1); r += s[a:a + n]; p += 9
        else: n = struct.unpack_from('<I', out, p + 1)[0]; r += out[p + 5:p + 5 + n]; p += 5 + n
    assert bytes(r) == t
    return bytes(out)

# ---- the base payload, kept as it is ----
s = open(base, newline='').read()
pk = gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]', '', s[s.index('#PAYLOAD') + 9:])))
jl = struct.unpack_from('<I', pk, 0)[0]; man = json.loads(pk[4:4 + jl]); blob = bytearray(pk[4 + jl:])

# ---- the heroes' troop commands (Gerald: test 45; Kendal / Regnier / Lucretia: Test 58) ----
HEROES = [('GERALD', 'Gerald', 'S_HIR_PL', 'W_HU_Cmd'), ('KENDAL', 'Kendal', 'S_ECL_PL', 'W_HU_Cmd'),
          ('REGNIER', 'Regnier', 'S_HEX_PL', 'W_DU_Cmd'), ('LUCRETIA', 'Lucretia', 'S_VEL_PL', 'W_DU_Cmd')]
def hero_bank(hx, hn, cx, cbank):
    """the Heroes bank W_PLR_<hn> with its command waves swapped for the Crusaders takes of the same cues"""
    hc, hb = xsb_cues(H + 'S_PLR_%s.xsb' % hx); cc, cb = xsb_cues(C + cx + '.xsb')
    assert hb[0] == 'W_PLR_' + hn and cb[0] == cbank and hb[1] == cb[1], (hb, cb)   # same reporter bank = the right pair
    cmd = C + cbank + '.xwb'; repl = {}
    for cue in sorted(hc):
        hw = [w for bk, w in hc[cue] if bk == 0]
        if not hw or cue.startswith('__'): continue
        cw = [w for bk, w in cc[cue] if bk == 0]
        assert len(cw) == len(hw), (hx, cue, hw, cw)
        for a, b in zip(hw, cw):
            assert a not in repl or repl[a][3] == b, (hx, cue)
            repl[a] = raw_entry(cmd, b) + (b,)
    assert len(repl) == 14, (hx, len(repl))
    # waves only an unused "__" cue plays (Lucretia's 7 __player_sound takes; codex: never played) -> a silent 1-sample PCM entry,
    # so no Heroes audio has to travel in the installer as literals
    unused = {w for cue in hc if cue.startswith('__') for bk, w in hc[cue] if bk == 0} - set(repl)
    assert not unused & {w for cue in hc if not cue.startswith('__') for bk, w in hc[cue] if bk == 0}
    for w in unused: repl[w] = ([1 << 4, 0 | (1 << 2) | (22050 << 5) | (2 << 23) | (1 << 31), 0, 2, 0, 0], b'\0\0', None, None)
    return swap_entries(H + 'W_PLR_%s.xwb' % hn, {k: v[:3] for k, v in repl.items()}), cmd
extras = []; lits = {}
for hx, hn, cx, cbank in HEROES:
    new, cmd = hero_bank(hx, hn, cx, cbank)
    src = open(cmd, 'rb').read()
    d = delta(src, new)
    lit = 0; p = 0
    while p < len(d):
        if d[p:p + 1] == b'C': p += 9
        else: n = struct.unpack_from('<I', d, p + 1)[0]; lit += n; p += 5 + n
    lits[hn] = lit
    extras.append(dict(out='Data\\SysVoice\\ENG\\W_PLR_%s.xwb' % hn, part='voices', src=cbank + '.xwb', dir='ENG', size=len(src), sha=sha(src), op='delta',
                       off=None, len=len(d), osha=sha(new), osize=len(new), bak='Data\\SysVoice\\ENG\\W_PLR_%s_original.xwb' % hn, _d=d))
# a base that already has extras (the published installer): take them off (they are the tail of the blob)
old = [m for m in man if m['out'].lower() in {e['out'].lower() for e in extras}]
if old:
    assert all(m.get('bak') for m in old) and min(m['off'] for m in old) == max(m['off'] + m['len'] for m in man if m not in old and m.get('off') is not None)
    cut = min(m['off'] for m in old); assert cut + sum(m['len'] for m in old) == len(blob)
    man = [m for m in man if m not in old]; del blob[cut:]
    print('took off', [(m['out'], m['osha'][:8]) for m in old])
outs = {e['out'].lower() for e in extras}
assert not any(m['out'].lower() in outs for m in man), 'base already has an extra - pass the plain mission build'
for e in extras:
    e['off'] = len(blob); blob += e.pop('_d'); man.append(e)
js = json.dumps(man, separators=(',', ':')).encode()
out = gzip.compress(struct.pack('<I', len(js)) + js + bytes(blob), 9, mtime=0)
_os_.makedirs(ROOT + 'dist', exist_ok=True)
open(ROOT + 'dist/crus_payload.bin', 'wb').write(out)
print('base entries', len(man) - len(extras), '+ extras', [(e['out'], e['len'], 'literal bytes %d' % lits[e['out'].split('W_PLR_')[1][:-4]], e['osha'][:8]) for e in extras],
      'payload', len(out))
