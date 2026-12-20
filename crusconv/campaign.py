"""Crusaders campaigns for Co-op Story (USER 2026-12-07): convert a Crusaders campaign's world map, castles, briefings and
ending to Heroes chapter files. Heroes.exe still has the four Crusaders campaigns as chapters 7-10 (table 0xA4C268:
7 Gerald, 8 Lucretia, 9 Kendal, 10 Regnier; W_PLR_GERALD... voices), and loads every world-map file by chapter number:

  Data\\Mission\\Worldmap\\WorldmapField_<n>.stg, WorldmapCastle%04d_<n>.stg, Data\\Map\\WMBLOCKINFO_<n>.DAT,
  Data\\Voice\\<L>\\(9000+n).xsb/.xwb (world-map voice), (9200+n) (briefing voice), UserTextTable(9300+n) (pub chatter).

usage: campaign.py CRUS_DATA_ROOT HEROES_LIST OUT_DIR LETTER [LETTER...]     (LETTER: H V E X)
  CRUS_DATA_ROOT as convert.py, plus Mission/Mission/Worldmap, Mission/Mission/Briefing and Map/Map (WMBLOCKINFO_*.DAT).
  HEROES_LIST: `dir /s /b` of the Heroes install (relative paths after 'KUF Heroes\\' are used).
Point names: WMBLOCKINFO ids 1801-1999 are Crusaders DefaultTextTable0000 lines; in Heroes those ids are Heroes' own place names
(SystemTextTable0000). Ids 2000-8999 are looked up in the current stage's user table (0x808AA0), so the names become
7000 + id (8801...) and are appended to the world map's user table (UserTextTable9040 for Gerald).
"""
import struct, sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convert

CHAPTER = {'H': 7, 'V': 8, 'E': 9, 'X': 10}
BLOCK = {'H': 'HN', 'V': 'VL', 'E': 'EL', 'X': 'HT'}       # Crusaders WMBLOCKINFO suffixes (kufc 0x4C6F..)
NAME_SHIFT = 7000

def main():
    croot, hlist, outd = sys.argv[1:4]; letters = sys.argv[4:]
    heroes = set()
    for l in open(hlist, encoding='latin1'):
        l = l.strip()
        i = l.lower().find('kuf heroes\\')
        if i >= 0: l = l[i + 11:]
        if l: heroes.add(l.lower())
    def hexists(rel): return rel.lower() in heroes
    def find(d, name):
        p = os.path.join(croot, d)
        for f in os.listdir(p):
            if f.lower() == name.lower(): return os.path.join(p, f)
    report = []
    for L in letters:
        n = CHAPTER[L]; log = ['campaign %s -> chapter %d' % (L, n)]; files = {}     # out rel path -> bytes or source path
        def put(rel, src):
            if hexists(rel): log.append('  ! CLASH would overwrite Heroes file ' + rel); raise SystemExit('\n'.join(log))
            files[rel] = src
        wm = 'Mission/Mission/Worldmap'
        # --- world map terrain + minimap (names stay, no clash) ---
        mapf = find(wm, 'Worldmap_%s.map' % L); put('Data\\Mission\\Worldmap\\Worldmap_%s.map' % L, mapf)
        dds = find(wm, 'worldmap_%s.dds' % L.lower()); put('Data\\Mission\\Worldmap\\worldmap_%s.dds' % L.lower(), dds)
        # --- cameras / light set of the world map: Crusaders' own, C_ prefixed where Heroes has the name ---
        cam = {}
        for k, nm in (('defcam', 'WorldMapDefault.cam'), ('usercam', 'worldmapUser.cam')):
            f = find('Camera/Camera', nm); nv = ('C_' + nm) if hexists('Data\\Camera\\' + nm) else nm
            put('Data\\Camera\\' + nv, f); cam[k] = nv
            if k == 'defcam':
                for suf in ('_', '@'):
                    b, e = os.path.splitext(nm); fv = find('Camera/Camera', b + suf + e)
                    if fv: put('Data\\Camera\\' + os.path.splitext(nv)[0] + suf + e, fv)
        def wm_rename(setname):
            def rename(k, v):
                if k == 'map': return 'Worldmap_%s.map' % L
                if k == 'minimap': return 'worldmap_%s.bmp' % L.lower()
                if k in cam: return cam[k]
                if k == 'set': return setname
                if k == 'sky': return 'cloud02.smfx'      # Heroes' world-map sky (Crusaders World_H01.SMF is in its .dat packs)
                if k == 'ai': return 'K2TroopAI.txt'      # Heroes' own (world map / castles have no troops)
                return v
            return rename
        # field script: its light set
        src = find(wm, 'WorldmapField_%s.stg' % L); data = open(src, 'rb').read()
        _, names0, _ = convert.convert_stg(data, lambda k, v: v, lambda u: u, [])
        sv = names0['set'][0]; sf = find('Set/Set', sv); snv = ('C_' + sv) if hexists('Data\\Set\\' + sv) else sv
        put('Data\\Set\\' + snv, sf)
        out, names, (dtt, utt) = convert.convert_stg(data, wm_rename(snv), lambda u: u, log)
        put('Data\\Mission\\Worldmap\\WorldmapField_%d.stg' % n, out); wm_utt = utt
        for f in sorted(os.listdir(os.path.join(croot, wm))):
            if f.lower().startswith('worldmapcastle') and f.lower().endswith('_%s.stg' % L.lower()):
                num = f[len('WorldmapCastle'):len('WorldmapCastle') + 4]
                o2, _, _ = convert.convert_stg(open(os.path.join(croot, wm, f), 'rb').read(), wm_rename(snv), lambda u: u, [])
                put('Data\\Mission\\Worldmap\\WorldmapCastle%s_%d.stg' % (num, n), o2)
        # --- points: WMBLOCKINFO_<n>.DAT with the place names moved to 7000 + id ---
        d = bytearray(open(find('Map/Map', 'WMBLOCKINFO_%s.DAT' % BLOCK[L]), 'rb').read())
        cnt = struct.unpack_from('<i', d, 8)[0]; p = 12; ids = []
        for i in range(cnt):
            for off in (0x18, 0x1C):
                t = struct.unpack_from('<i', d, p + off)[0]
                if 1801 <= t <= 1999: struct.pack_into('<i', d, p + off, t + NAME_SHIFT); ids.append(t)
            nl = struct.unpack_from('<i', d, p + 0x20)[0]; p += 36 + 8 * nl
            p += 4 + struct.unpack_from('<i', d, p)[0]
        assert p == len(d), 'WMBLOCKINFO parse'
        put('Data\\Map\\WMBLOCKINFO_%d.DAT' % n, bytes(d))
        # --- world-map text: Crusaders table + the place names ---
        dt = {}
        for l in open(find('ENG/ENG', 'DefaultTextTable0000_ENG.txt'), 'rb').read().split(b'\n'):
            s = l.strip(b'\r')
            num = s.split(b' ', 1)[0].split(b'\t', 1)[0]
            if num.isdigit() and 1801 <= int(num) <= 1999: dt[int(num)] = s[len(num):].strip()
        tt = open(find('ENG/ENG', 'UserTextTable%04d_ENG.txt' % wm_utt), 'rb').read()
        have = set()
        for l in tt.split(b'\n'):
            num = l.strip().split(b'\t', 1)[0].split(b' ', 1)[0]
            if num.isdigit(): have.add(int(num))
        add = b''
        for i in sorted(set(ids)):
            assert i + NAME_SHIFT not in have, 'id %d already in the table' % (i + NAME_SHIFT)
            add += b'%d\t%s\r\n' % (i + NAME_SHIFT, dt.get(i, b'""'))
        if not tt.endswith(b'\n'): tt += b'\r\n'
        tt += b'// Battle for Bersia MP: place names (Crusaders DefaultTextTable0000 1801-1999 + 7000)\r\n' + add
        put('Data\\Text\\ENG\\UserTextTable%d_ENG.txt' % wm_utt, tt)
        log.append('  %d place-name texts -> %d..%d in UserTextTable%d' % (len(set(ids)), min(ids) + NAME_SHIFT, max(ids) + NAME_SHIFT, wm_utt))
        # --- pub chatter (9300 + n), world-map voice (9000 + n), briefing voice (9200 + n) ---
        put('Data\\Text\\ENG\\UserTextTable%d_ENG.txt' % (9300 + n), find('ENG/ENG', 'TextTable_Pub_%s_ENG.txt' % L))
        for nm, num in (('Worldmap_%s' % L, 9000 + n), ('Briefing_%s' % L, 9200 + n)):
            for ext in ('.xsb', '.xwb'):
                put('Data\\Voice\\ENG\\%d%s' % (num, ext), find('ENGvoice/ENG', nm + ext))
        # --- briefings: same conversion as the missions (camera / set renames as convert.py) ---
        bdir = 'Mission/Mission/Briefing'; butt = set()
        for f in sorted(os.listdir(os.path.join(croot, bdir))):
            if not (f.upper().startswith(L) and f.lower().endswith('.stg')): continue
            def brename(k, v):
                if k == 'sky': return 'cloud10.smf'          # Heroes' briefing sky (briefing 0000); Crusaders stage03_sky02.smf is in its packs
                if not v or k in ('map', 'minimap', 'ai'): return v
                fold = {'set': ('Set/Set', 'Data\\Set'), 'defcam': ('Camera/Camera', 'Data\\Camera'), 'usercam': ('Camera/Camera', 'Data\\Camera')}[k]
                fs = find(fold[0], v)
                if fs is None: return '(10)000227.set' if k == 'set' else v   # 000015.set is missing in Crusaders too: Heroes' briefing 0000 light
                nv = ('C_' + v) if hexists(fold[1] + '\\' + v) else v
                rel = fold[1] + '\\' + nv
                if rel not in files and not hexists(rel): put(rel, fs)
                if k == 'defcam':
                    b, e = os.path.splitext(v)
                    for suf in ('_', '@'):
                        fv = find(fold[0], b + suf + e); r2 = fold[1] + '\\' + os.path.splitext(nv)[0] + suf + e
                        if fv and r2 not in files and not hexists(r2): put(r2, fv)
                return nv
            ob, _, (_, bu) = convert.convert_stg(open(os.path.join(croot, bdir, f), 'rb').read(), brename, lambda u: convert.TEXT_BASE + u, [])   # as the missions: Crusaders table N -> 10000 + N (Heroes loads UserTextTable%04d: N = 20 would be Heroes' 0020)
            put('Data\\Mission\\Briefing\\' + f, ob); butt.add(bu)
        for bu in sorted(butt):
            put('Data\\Text\\ENG\\UserTextTable%d_ENG.txt' % (convert.TEXT_BASE + bu), find('ENG/ENG', 'UserTextTable%04d_ENG.txt' % bu))
        log.append('  briefings: %d, text tables %s' % (sum(1 for r in files if '\\Briefing\\' in r), sorted(butt)))
        # --- write ---
        for rel, s in sorted(files.items()):
            p = os.path.join(outd, *rel.split('\\')); os.makedirs(os.path.dirname(p), exist_ok=True)
            if isinstance(s, (bytes, bytearray)): open(p, 'wb').write(s)
            else: shutil.copyfile(s, p)
            log.append('  wrote ' + rel)
        report += log
    print('\n'.join(report))

if __name__ == '__main__': main()
