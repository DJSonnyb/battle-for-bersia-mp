"""t32 - Test 55d: the installer's check step for real upgrade paths (USER 2026-12-15 16:33: nobody could update to Test 55 / 55b -
"Data\\FX\\HealingTreeB.fxb is not the Steam version ... no original backup was found"). Re-implements the PowerShell plan of
scripts/exe_patcher.py (ok / build / build from backup / any / optional / STOP) on the file list of dist's installer and of the
published test installers (tb repository history), for: a plain Steam folder, and a folder where an earlier test was installed.
Also: every file without a Steam original is 'any' (installs over anything). Needs KUF_GAME / KUF_HEROES_EXE.
usage: t32_installer.py"""
import re, base64, gzip, struct, json, hashlib, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); TB = '/home/claude/tb'
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def files(s):
    pay = gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]', '', s[s.index('#PAYLOAD') + 8:])))
    jl = struct.unpack_from('<I', pay, 0)[0]; return json.loads(pay[4:4 + jl])['files']
def tb(commit, name): return subprocess.run(['git', '-C', TB, 'show', '%s:%s' % (commit, name)], capture_output=True).stdout.decode('latin1')
G = os.environ.get('KUF_GAME', '/home/claude/game'); X = os.environ.get('KUF_HEROES_EXE', '/mnt/user-data/attachments/f42b09a3-1490-5fae-8d0b-667a7c7a7ca7/cd760580-Heroes.exe')
def steam(p):
    q = X if p == 'Heroes.exe' else os.path.join(G, *p.split('\\'))
    return hashlib.sha256(open(q, 'rb').read()).hexdigest() if os.path.exists(q) else ''
def stops(new, olds):
    st = {f['path']: steam(f['path']) for f in new}; st = {k: v for k, v in st.items() if v}; bk = {}
    for of in olds:
        for f in of:
            if st.get(f['path']) == f['osha'] and f['osize'] and f['bak'] not in bk: bk[f['bak']] = f['osha']
            st[f['path']] = f['nsha']
    out = []
    for f in new:
        hd = st.get(f['path'], ''); hb = bk.get(f['bak'], '')
        if hd in (f['nsha'], f['osha']) or hb == f['osha'] or f['any'] or f.get('opt'): continue
        out.append(f['path'])
    return out
new = files(open(os.path.join(ROOT, 'dist/BattleForBersiaMP_v1.5.1_Install.bat'), newline='').read())
check('every file without a Steam original installs over anything (any)', [f['path'] for f in new if not f['osize'] and not f['any']], [])
t51, t54, t55b = (files(tb(c, f)) for c, f in (('46c4f3d', 'BattleForBersiaMP_v1.5.1-test51_Install.bat'), ('326f212', 'BattleForBersiaMP_v1.5.1-test54_Install.bat'),
                                                ('9849663', 'BattleForBersiaMP_v1.5.1-test55b_Install.bat')))
check('this installer: plain Steam folder, over Test 51, over Test 54, over 51 then 54: nothing stops it',
      [stops(new, []), stops(new, [t51]), stops(new, [t54]), stops(new, [t51, t54])], [[], [], [], []])
check('the published Test 55b installer stopped on HealingTreeB.fxb (the reported error)', [stops(t55b, []), stops(t55b, [t54])], [['Data\\FX\\HealingTreeB.fxb']] * 2)
print('installer upgrade paths: %d checks, %d problems' % (n, bad))
