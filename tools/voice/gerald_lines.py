"""List every line Gerald (portrait 0) speaks in the Heroes mission scripts (or Crusaders ones with --crus), with its text and voice cue.
usage: gerald_lines.py [--crus] MISSION_DIR TEXT_DIR OUT.csv   (MISSION_DIR searched recursively)"""
import struct, sys, os, glob, re, csv
SAY = {6: 'CharSay', 89: 'CharSayEx', 504: 'BriefingSay', 700: 'WorldCharSay'}
CRUS = '--crus' in sys.argv
if CRUS: sys.argv.remove('--crus')
def walk(data):
    p = 0
    def u(f):
        nonlocal p; v = struct.unpack_from(f, data, p); p += struct.calcsize(f); return v
    ver, my = u('<Ii'); p += 32 + 32 if CRUS else 8 + 8 + 8   # Crusaders: int32 types / groups, no team colours
    rest = data[p:p + 7 * 64 + 4 + 64 + 4 + 4 + 8 + 4 + 12 + 4]; p += len(rest)
    dtt, utt = struct.unpack_from('<hh', rest, 448)
    n, = u('<I'); p += n * (544 if CRUS else 548)
    nr, = u('<I'); p += nr * 84
    nv, = u('<I')
    for i in range(nv):
        p += 64; u('<i'); t, = u('<i')
        if t == 2: L, = u('<I'); p += L
        else: u('<i')
    ng, = u('<I'); out = []
    for g in range(ng):
        gid, nt = u('<II')
        for t in range(nt):
            tname = data[p:p + 64].split(b'\0')[0].decode('cp949', 'replace'); p += 64; u('<I')
            for kind in 'CA':
                cnt, = u('<I')
                for o in range(cnt):
                    op, na = u('<II'); args = []
                    for a in range(na):
                        ty, = u('<I')
                        if ty == 2: L, = u('<I'); args.append(data[p:p + L]); p += L
                        else: args.append(struct.unpack_from('<i', data, p)[0]); p += 4
                    if kind == 'A': out.append((tname, op, args))
    return utt, out
def texts(path):
    d = {}
    if not os.path.exists(path): return d
    for l in open(path, encoding='latin1'):
        m = re.match(r'\s*(\d+)\s+"((?:[^"\\]|\\.)*)"(?:\s*,\s*"([^"]*)")?', l)
        if m: d[int(m.group(1))] = (m.group(2), m.group(3) or '')
    return d
mis, txt, outcsv = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []; bad = []
for f in sorted(glob.glob(os.path.join(mis, '**', '*.stg'), recursive=True)):
    try: utt, acts = walk(open(f, 'rb').read())
    except Exception as e: bad.append((os.path.basename(f), str(e))); continue
    T = texts(os.path.join(txt, 'UserTextTable%04d_ENG.txt' % utt))
    for tname, op, a in acts:
        pairs = []
        if op in SAY: pairs = [(a[0], a[1])]
        elif op == 160: pairs = [(a[i], a[i + 1]) for i in range(0, len(a) - 1, 2) if isinstance(a[i], int) and a[i] >= 0]
        for por, tid in pairs:
            if por == 0:
                s, cue = T.get(tid, ('(text %d not in table %04d)' % (tid, utt), ''))
                rows.append((os.path.basename(f)[:-4], utt, tid, cue, SAY.get(op, 'CharRandomSay'), s))
seen = set(); uniq = []
for r in rows:
    k = (r[1], r[2])
    if k not in seen: seen.add(k); uniq.append(r)
with open(outcsv, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo); w.writerow(['stage', 'text_table', 'text_id', 'voice_cue', 'action', 'line']); w.writerows(uniq)
print('stages', len(glob.glob(os.path.join(mis, '**', '*.stg'), recursive=True)), 'unreadable', len(bad), bad[:3])
print('Gerald lines', len(uniq), 'voiced', sum(1 for r in uniq if r[3]))
banks = {}
for r in uniq:
    if r[3]: banks.setdefault(r[3].rsplit('_', 1)[0], 0); banks[r[3].rsplit('_', 1)[0]] += 1
print('voice banks:', banks)
