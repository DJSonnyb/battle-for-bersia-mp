"""Bersia Map Forge: built-in troop kinds for the Waves page (writes troopkinds.js).

One troop record (0x224 bytes, as in a .stg) per troop kind, so a map maker can add any kind to a wave without borrowing it
from another map. Taken from the game's own missions: for each job the most common set-up (soldier model and look, formation,
troop type, race), preferring enemy troops of the Live maps. Kinds no mission uses are made from a close kind with the values the
game itself would use - the same fields the in-game Randomiser sets (net/eq.c stg_setjob): job, soldier model and look (Heroes.exe
soldier table 0xA4A120, our jobs from scripts/jobs_gen.py), formation and troop type (TroopInfo) and race (0x583500).

  KUF_GAME=/path/to/KUF Heroes  KUF_HEROES_EXE=/path/to/Heroes.exe  python3 make_troopkinds.py
"""
import base64, collections, glob, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
os.environ['KUF_ENCA'] = '1'   # USER 2026-12-20: the new jobs are only listed in the E build (KUF_ENCA, as build.sh) - 61-74 were missing
import jobs_gen as jg

GAME = os.environ.get('KUF_GAME', '/home/claude/game'); EXE = os.environ.get('KUF_HEROES_EXE', '/home/claude/H.exe')
SZ = 0x224
d = open(EXE, 'rb').read()
pe = struct.unpack_from('<I', d, 0x3c)[0]; ns = struct.unpack_from('<H', d, pe + 6)[0]; oh = struct.unpack_from('<H', d, pe + 20)[0]
def off(v):
    v -= 0x400000
    for i in range(ns):
        o = pe + 24 + oh + i * 40; vs, va, rs, ro = struct.unpack_from('<IIII', d, o + 8)
        if va <= v < va + max(vs, rs): return ro + v - va
def jsold(j): return struct.unpack_from('<3i', d, off(0xA4A120) + j * 12)

recs = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(GAME, 'Data', 'Mission', '**', '*.stg'), recursive=True)):
    b = open(f, 'rb').read()
    if len(b) < 592 or struct.unpack_from('<i', b, 0)[0] != 0x3E9: continue
    H = b[8:16]; cnt = struct.unpack_from('<I', b, 584)[0]; live = os.sep + 'Live' + os.sep in f
    for i in range(cnt):
        if 588 + (i + 1) * SZ > len(b): break
        t = b[588 + i * SZ: 588 + (i + 1) * SZ]; j = struct.unpack_from('<i', t, 0x1c4)[0]; u = struct.unpack_from('<h', t, 0x194)[0]
        if j < 0 or u < 0 or t[0x25]: continue                     # no player-controlled (hero) troops
        key = (u, struct.unpack_from('<h', t, 0x196)[0], struct.unpack_from('<i', t, 0x198)[0], struct.unpack_from('<i', t, 0x19c)[0],
               struct.unpack_from('<i', t, 0x1c8)[0], t[0x51])
        enemy = t[0x24] < 8 and H[t[0x24]] == 3
        recs[j].append((key, (not live, not enemy, t[0x58] != 0), t))

def clean(t, j, name):
    r = bytearray(t)
    r[0:32] = name.encode('ascii')[:31].ljust(32, b'\0')
    struct.pack_into('<i', r, 0x20, 0); r[0x24:0x28] = b'\0\0\0\0'
    r[0x48:0x51] = b'\0' * 9                                       # position, facing
    r[0x58] = 0; r[0x59] = 255                                    # no leader (the game's usual for computer troops)
    r[0x5b] = 1; r[0xA0] = 0xFF                                    # level from the wave group; random spawn area
    struct.pack_into('<i', r, 0x1c4, j)
    return bytes(r)

NAMES = {0: 'Archer', 1: 'Longbow', 2: 'Infantry', 3: 'Spearmen', 4: 'Heavy Infantry', 5: 'Knight', 6: 'Paladin', 7: 'Cavalry',
         8: 'Heavy Cavalry', 9: 'Storm Rider', 10: 'Sapper', 11: 'Pyrotechnician', 12: 'Bomber Wing', 13: 'Mortar', 14: 'Ballista',
         15: 'Ballista 2', 16: 'Catapult', 17: 'Battaloon', 18: 'Dark Elf Archer', 19: 'Cavalry Archer', 20: 'Dark Elf Fighter',
         21: 'Dark Knight', 22: 'Dark Cavalry', 23: 'Orc Infantry', 24: 'Orc Rider', 25: 'Orc Heavy Rider', 26: 'Orc Axemen',
         27: 'Orc Heavy', 28: 'Orc Sapper', 29: 'Scorpion', 30: 'Swamp Mammoth', 31: 'Dirigible', 32: 'Black Wyvern', 33: 'Ghoul',
         34: 'Bone Dragon', 37: 'Exploding Ghoul', 38: 'Encablossa', 39: 'Encablossa Flyer', 40: 'Encablossa Spitter',
         43: 'Earth Golem', 44: 'Ice Maiden', 45: 'Thunder Rhino', 46: 'Flame Wraith', 47: 'Earth Golem D1', 48: 'Ice Maiden D1',
         49: 'Thunder Rhino D1', 50: 'Flame Wraith D1', 51: 'Earth Golem D2', 52: 'Ice Maiden D2', 53: 'Thunder Rhino D2',
         54: 'Flame Wraith D2', 55: 'Encablossa Infested'}
for x in jg.NEWJOBS: NAMES[x['id']] = x['name']
out = {}
for j in NAMES:
    if j not in recs: continue
    top = collections.Counter(k for k, _, _ in recs[j]).most_common(1)[0][0]
    best = sorted((p, t) for k, p, t in recs[j] if k == top)[0][1]
    out[j] = clean(best, j, NAMES[j])
# kinds no mission uses: (job, made from, troop type, formation w x d, race)
RACE = {11: 0, 15: 0, 17: 5, 37: 0, 39: 4}
DERIVED = [(11, 10, 11, (5, 5)), (15, 14, 33, (3, 1)), (17, 12, 32, (1, 1)), (37, 33, 12, (1, 1)), (39, 38, 7, (1, 1))]
for j in range(47, 55):
    b0 = 43 + (j - 47) % 4; t = out[b0]
    DERIVED.append((j, b0, struct.unpack_from('<i', t, 0x1c8)[0], struct.unpack_from('<2i', t, 0x198), 8 if j < 51 else 9))
def derive(lst):
    for e in lst:
        j, b0, ty, (w, dd) = e[:4]
        race = e[4] if len(e) > 4 else RACE[j]
        ch, lk = (e[5], 0) if len(e) > 5 else jsold(j)[:2]
        r = bytearray(clean(out[b0], j, NAMES[j]))
        struct.pack_into('<hh', r, 0x194, ch, lk); struct.pack_into('<ii', r, 0x198, w, dd); struct.pack_into('<i', r, 0x1c8, ty); r[0x51] = race
        out[j] = bytes(r)
derive(DERIVED); DERIVED = []   # the game's derived kinds first: a new job may be based on one (Enca Flyer 64 on 39)
for x in jg.NEWJOBS:
    t = out[x['base']]
    form = (x['ti'][27], x['ti'][28]) if 27 in x['ti'] and 28 in x['ti'] else struct.unpack_from('<2i', t, 0x198)   # TroopInfo cols / rows
    ty = x['ti'].get(1, struct.unpack_from('<i', t, 0x1c8)[0])   # USER 2026-12-20: the job's own troop type (the Scorpion Catapult: 9, not the Scorpion's 15)
    DERIVED.append((x['id'], x['base'], ty, form, t[0x51], x['ch']))
derive(DERIVED)

js = ['/* Bersia Map Forge: built-in troop kinds (one .stg troop record per job, base64) - made by make_troopkinds.py, do not edit */',
      'const TROOPKINDS = {']
for j in sorted(out): js.append(f"  {j}: '{base64.b64encode(out[j]).decode()}',")
js.append('};')
open(os.path.join(HERE, 'troopkinds.js'), 'w').write('\n'.join(js) + '\n')
print(len(out), 'kinds:', sorted(out))
for j in sorted(out):
    t = out[j]; print(j, NAMES[j], 'unit', struct.unpack_from('<hh', t, 0x194), 'form', struct.unpack_from('<2i', t, 0x198), 'type', struct.unpack_from('<i', t, 0x1c8)[0], 'race', t[0x51])
